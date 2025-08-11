from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ComparativeStatement(models.Model):
    _name = "comparative.statement"
    _inherit = ["mail.thread", "mail.activity.mixin", "image.mixin"]
    _description = "Comparative Statement"

    name = fields.Char(string="Name", readonly=True, default="New", copy=False)
    date = fields.Date(string="Date", default=fields.Date.context_today, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", default=lambda self: self.env.company)
    user_id = fields.Many2one("res.users", string="Requested By", default=lambda self: self.env.user)
    rfq_id = fields.Many2one("request.for.quotation", string="Request for Quotation")
    cs_line_ids = fields.One2many(
        "comparative.statement.line",
        "comparative_statement_id",
        string="Comparative Statement Lines",
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("approval_pending", "Approval Pending"),
            ("approved", "Approved"),
            ("cancel", "Cancelled"),
        ], default="draft", string="Status"
    )
    approval_config_id = fields.Many2one(
        'approval.config', string='Approval Type', compute='_compute_approval_config_id', store=True
    )

    def _get_default_approval_stage(self):
        return self.env['approval.line'].search(
            [('config_id.approval_type', '=', 'cs'), ('company_id', '=', self.env.company.id)],
            order="sequence asc", limit=1
        ).id

    approval_stage_id = fields.Many2one(
        "approval.line", "Approval Stage",
        domain="[('config_id', '=', approval_config_id), ('company_id', '=', company_id), ('config_id', '!=', False)]",
        default=_get_default_approval_stage,
        copy=False, tracking=True,
    )
    approval_history_line_ids = fields.One2many(
        "cs.approval.history", "cs_id", string="Approval History"
    )
    quotation_chosen = fields.Boolean(string="Quotation Chosen", default=False)
    purchase_order_id = fields.Many2one("purchase.order", string="Purchase Order")
    requisition_master_ids = fields.Many2many('requisition.master', string="Purchase Requisition")
    cs_product_line_ids = fields.One2many("cs.product.line", "cs_id", string="CS Product Lines")

    @api.depends('company_id')
    def _compute_approval_config_id(self):
        for record in self:
            approval = self.env['approval.config'].search(
                [('approval_type', '=', 'cs'), ('company_id', '=', self.env.company.id)], limit=1,
            )
            record.approval_config_id = approval.id if approval else False

    @api.onchange('approval_config_id')
    def onchange_approval_config_id(self):
        for rec in self:
            if rec.approval_config_id:
                rec.approval_stage_id = self.env["approval.line"].search([
                    ('config_id', '=', rec.approval_config_id.id)
                ], limit=1).id

    def prepare_pr_line_cs_ref_values(self):
        for line in self.cs_product_line_ids:
            line.pr_line_id.cs_ref_id = self.id
            line.pr_line_id.qo_quantity = line.product_uom_qty
            line.pr_line_id.qo_unit_price = line.unit_price
            line.pr_line_id.qo_price_subtotal = line.price_subtotal
            line.pr_line_id.qo_partner_id = line.selected_partner_id

    def final_approved(self):
        for rec in self:
            if any(status != 'chosen' for status in self.mapped('cs_product_line_ids.status')):
                raise UserError("All CS Product Lines must be chosen before final approval.")
            else:
                # Prepare and Update PR line CS Reference Values
                self.prepare_pr_line_cs_ref_values()

            final_approved = self.env["cs.approval.history"].search(
                [("action_type", "=", "authorized")],
                order="id desc",  # Ensure it's ascending to get the immediate next stage
                limit=1,
            )
            return final_approved.user_id.name

    def get_user_department(self):
        for rec in self:
            employee = (
                self.env["hr.employee"]
                .sudo()
                .search([("user_id", "=", rec.user_id.id)], limit=1)
            )

            # Get department
            if not employee.department_id.name:
                return
            return employee.department_id.name

    def unlink(self):
        for rec in self:
            if rec.state in ("draft", "approval_pending", "approved", "cancel"):
                raise UserError(_("Ohh! You can't deleted."))
        return super().unlink()

    def _log_approval_history(self, from_stage, to_stage, notes=""):
        self.env["cs.approval.history"].sudo().create(
            {
                "action_type": "authorized",
                "cs_id": self.id,
                "date": fields.Datetime.now(),
                "stage_id": from_stage.id,
                "user_id": self.env.user.id,
            }
        )

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = (
            self.env["approval.line"]
            .sudo()
            .search(
                [
                    ("config_id.approval_type", "=", "cs"),
                    ('company_id', '=', self.company_id.id),
                    ("sequence", ">", current_stage.sequence),
                ],
                order="sequence asc",
                limit=1,
            )
        )

        if next_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = "approval_pending"
        elif next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        elif not next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            final_approval_user = self.final_approved()
            self.sudo().write({"state": "approved"})

    def action_sent_back(self, notes=""):
        self.ensure_one()
        current_stage = self.approval_stage_id

        # Find the previous stage
        previous_stage = (
            self.env["approval.line"]
            .sudo()
            .search(
                [
                    ("config_id.approval_type", "=", "cs"),
                    ("sequence", "<", current_stage.sequence),
                ],
                order="sequence DESC",
                limit=1,
            )
        )

        if not previous_stage:
            raise UserError(
                _("This is the first stage, you cannot send it back further.")
            )

        # Check if the user is allowed to send back to the previous stage
        if previous_stage and self.env.user in current_stage.user_ids:
            # self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.state = "approval_pending"
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def button_sent_back(self):
        return {
            "name": "Approval Send Back",
            "type": "ir.actions.act_window",
            "view_type": "form",
            "view_mode": "form",
            "res_model": "sent.back.wizard.cs",
            "view_id": self.env.ref("misl_rfq.cs_send_back_note_form").id,
            "target": "new",
        }

    def button_cancel(self):
        for rec in self:
            rec.state = "cancel"

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = self.env["ir.sequence"].next_by_code(
                    "comparative.statement"
                ) or _("New")
        return super(ComparativeStatement, self).create(vals_list)

    def action_compare_quotation_lines(self):
        quotation_orders = self.mapped("cs_line_ids.quotation_order_id")
        if not quotation_orders:
            raise UserError(
                _("No quotation orders are linked to this Comparative Statement.")
            )

        ctx = dict(
            self.env.context,
            search_default_groupby_product=True,
            comparative_statement_id=self.id,
            cs_state=self.state,
        )

        view_id = self.env.ref("misl_rfq.view_quotation_order_line_list").id

        return {
            "name": _("Compare Quotation Lines"),
            "type": "ir.actions.act_window",
            "view_mode": "list",
            "res_model": "quotation.order.line",
            "views": [(view_id, "list")],
            "domain": [("quotation_id", "in", quotation_orders.ids)],
            "context": ctx,
        }

    def button_view_purchase_order(self):
        self.ensure_one()
        return {
            "name": _("Purchase Order"),
            "type": "ir.actions.act_window",
            "res_model": "purchase.order",
            "view_mode": "form",
            "res_id": self.purchase_order_id.id,
            "target": "current",
        }

    def button_view_purchase_requisition(self):
        self.ensure_one()
        return {
            "name": _("Purchase Requisition"),
            "type": "ir.actions.act_window",
            "res_model": "requisition.master",
            "view_mode": "list,form",
            "domain": [("id", "in", self.requisition_master_ids.ids)],
            "target": "current",
        }

    def action_prepare_comparative_report_data(self):
        self.ensure_one()

        product_wise_data = {}
        vendor_totals = {}
        vendor_terms = {}

        for cs_line in self.cs_line_ids:
            quotation_order = cs_line.quotation_order_id

            for line in quotation_order.quotation_line_ids:
                product_name = line.product_id.name

                if product_name not in product_wise_data:
                    product_wise_data[product_name] = {
                        "product": product_name,
                        "vendors": [],
                        "remarks": line.remarks,
                    }

                product_wise_data[product_name]["vendors"].append(
                    {
                        "vendor": quotation_order.partner_id.name,
                        "quantity": line.quantity,
                        "unit_price": line.unit_price,
                        "price_subtotal": line.price_subtotal,
                        "terms_and_condition": quotation_order.terms_and_condition,
                    }
                )

                vendor_name = quotation_order.partner_id.name
                if vendor_name not in vendor_totals:
                    vendor_totals[vendor_name] = 0
                vendor_totals[vendor_name] += line.price_subtotal

                if vendor_name not in vendor_terms:
                    vendor_terms[vendor_name] = {
                        "tc": quotation_order.terms_and_condition,
                        # "approve": "Chosen" if cs_line.status == "chosen" else "",
                    }

        report_data = list(product_wise_data.values())

        for cs_product in self.cs_product_line_ids:
            product_wise_data[cs_product.product_id.name]["approve"] = cs_product.selected_partner_id.name

        return {
            "report_data": report_data,
            "vendor_totals": vendor_totals,
            "vendor_terms": vendor_terms,
        }

    def action_generate_report(self):
        """NOTE:: Currently this method not used from button.
        These functionalities move to action "pasha_procurement_report" module.
        """
        self.ensure_one()

        report_data = self.action_prepare_comparative_report_data()

        return self.env.ref(
            "misl_rfq.comparative_statement_report_action"
        ).report_action(self)


class ComparativeStatementLine(models.Model):
    _name = "comparative.statement.line"
    _description = "Comparative Statement Line"

    rfq_id = fields.Many2one("request.for.quotation", string="RFQ")
    quotation_order_id = fields.Many2one("quotation.order", string="Quotation Order")
    partner_id = fields.Many2one("res.partner", string="Vendor")
    total_price = fields.Float(string="Total Price")
    comparative_statement_id = fields.Many2one("comparative.statement", string="Comparative Statement")
    requisition_master_ids = fields.Many2many('requisition.master', string="Purchase Requisition")


class CSProductLine(models.Model):
    _name = "cs.product.line"
    _inherit = ["mail.thread", "mail.activity.mixin", "image.mixin"]
    _description = "CS Product Line"

    cs_id = fields.Many2one('comparative.statement', string='CS')
    rfq_id = fields.Many2one("request.for.quotation", string="RFQ")
    pr_id = fields.Many2one('requisition.master', string="Purchase Requisition")
    pr_line_id = fields.Many2one('requisition.product.service')
    product_id = fields.Many2one(comodel_name='product.product', string='Product', ondelete='cascade')
    product_uom_qty = fields.Float(string='Quantity', default=1.0, tracking=True)
    uom_id = fields.Many2one(comodel_name='uom.uom', string='Unit of Measure', store=True)
    unit_price = fields.Float(string="Unit Price", default=1.0)
    price_subtotal = fields.Float(string="Subtotal Price", default=1.0)
    selected_partner_id = fields.Many2one("res.partner", string="Selected Vendor")
    lowest_bidding_price = fields.Float(string="Lowest Bidding Price")
    lowest_bidder_id = fields.Many2one("res.partner", string="Lowest Bidder")
    status = fields.Selection(
        [("chosen", "Chosen"), ("not_chosen", "Not Chosen")], default="not_chosen", string="Status",
    )

    @api.onchange('product_uom_qty', 'unit_price')
    def _onchange_subtotal_price(self):
        for rec in self:
            rec.price_subtotal = rec.product_uom_qty * rec.unit_price