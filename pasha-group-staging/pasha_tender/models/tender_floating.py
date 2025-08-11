from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class TenderFloating(models.Model):
    _name = 'tender.floating'
    _description = 'Tender Floating Information'
    _order = 'id desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Reference', default="New", tracking=True)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    requested_by = fields.Many2one(
        'res.users',
        string='Requested By',
        default=lambda self: self.env.user,
        tracking=True
    )
    pe_name = fields.Char(string='PE Name', tracking=True)
    bid_package_no = fields.Char(string='BID Package', tracking=True)
    lot_no = fields.Char(string='Lot No', tracking=True)
    sub_package_no = fields.Char(string='Sub package No', tracking=True)
    e_gp_id = fields.Char(string='e-GP ID', tracking=True)
    client_id = fields.Many2one(
        'res.partner', string='Client', tracking=True)
    source_of_fund = fields.Char(string='Source of Fund', tracking=True)
    submission_datetime = fields.Datetime(string='Submission Date & Time', tracking=True)
    tender_name = fields.Char(string='Tender Name', tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('purchased', 'Purchased'),
        ('submitted', 'Submitted'),
        ('is_won', 'Won'),
        ('completed', 'Completed'),
        ('cancel', 'Cancel')
    ], default='draft', tracking=True, string='Status')
    selection_state = fields.Selection([
        ('selected', 'Selected'),
        ('not_selected', 'Not Selected'),
    ], string='Selection Status', tracking=True)
    # purchase_count = fields.Integer(compute='_compute_purchase_count', string='Purchase Count')
    tender_line_ids = fields.One2many('tender.floating.line', 'tender_id', string='Tender Lines')
    tender_price = fields.Float(string='Tender Purchase Price', tracking=True)
    purchase_order_id = fields.Many2one('purchase.order', string='Purchase Order', tracking=True)
    money_requisition_id = fields.Many2one('money.requisition', string='Money Requisition', tracking=True)
    event_ids = fields.One2many('calendar.event', 'tender_id', string='Events')
    event_count = fields.Integer(compute='_compute_event_count', string='Event Count')
    joint_venture_ids = fields.One2many('joint.venture', 'tender_id', string='Joint Ventures')
    joint_venture_count = fields.Integer(compute='_compute_joint_venture_count', string='Joint Venture Count')
    procurement_type = fields.Selection([
        ('nct', 'National Competitive Tender'),
        ('ict', 'International Competitive Tender'),
    ], string='Procurement Type', default='nct', tracking=True)
    tender_type = fields.Selection([
        ('local_tender', 'Local Tender'),
        ('international_tender', 'International Tender'),
    ], string='Tender Type', default='local_tender', tracking=True)
    tender_submission_type = fields.Selection([
        ('online', 'Online'),
        ('offline', 'Offline'),
    ], string='Tender Submission Type', default='online', tracking=True)
    estimated_total_cost_price = fields.Float(
        string='Estimated Cost Total Price', compute='_compute_estimated_total_cost_price', store=True, tracking=True)
    actual_est_total_price = fields.Float(
        string='Actual Total Price', compute='_compute_actual_est_total_price', store=True, tracking=True)
    tender_publication_date = fields.Date(string='Tender Publication Date', tracking=True)
    total_quantity = fields.Float(string='Total Quantity', compute='_compute_total_quantity', store=True, tracking=True)
    bank_guarantee_ids = fields.One2many('bank.guarantee', 'tender_id', string='Bank Guarantees')
    bank_guarantee_count = fields.Integer(compute='_compute_bank_guarantee_count', string='Bank Guarantee Count')
    tender_opening_ids = fields.One2many('tender.opening', 'tender_id', string='Tender Opening')
    performance_guarantee_ids = fields.One2many('performance.guarantee', 'tender_id', string='Performance Guarantees')
    performance_guarantee_count = fields.Integer(compute='_compute_performance_guarantee_count',
                                                 string='Performance Guarantee Count')
    adv_performance_guarantee_ids = fields.One2many('advance.performance.guarantee', 'tender_id', string='Advance Performance Guarantees')
    adv_performance_guarantee_count = fields.Integer(compute='_compute_adv_performance_guarantee_count',
                                                     string='Advance Performance Guarantee Count')
    tender_opening_count = fields.Integer(compute='_compute_tender_opening_count', string='Tender Opening Count')
    tender_preparation_ids = fields.One2many('tender.preparation', 'tender_id', string='Tender Preparation',
                                             tracking=True)
    tender_preparation_count = fields.Integer(compute='_compute_tender_preparation_count',
                                              string='Tender Preparation Count')
    contract_number = fields.Char(string='Contract Number', tracking=True)
    contract_price = fields.Float(string='Contract Price', tracking=True)
    contract_date = fields.Date(string='Contract Signing Date', tracking=True)
    agreement = fields.Binary(string='Agreement', tracking=True)
    is_contract_sign_mail_sent = fields.Boolean(string='Contract Sign Mail Sent?', default=False)
    contract_description = fields.Html(string='Contract Description')
    is_pg_mail_sent = fields.Boolean(string='PG Mail Sent?', default=False)
    noa_receive_date = fields.Date(string='NOA Receive Date', tracking=True)
    insurance = fields.Binary(string='Insurance', tracking=True)
    warranty = fields.Binary(string='Warranty', tracking=True)
    tender_delivery_schedule_ids = fields.One2many(
        'tender.delivery.schedule', 'tender_id', string='Delivery Schedule')
    preparation_status = fields.Selection([
        ('prepared', 'Prepared'),
        ('not_prepared', 'Not Prepared'),
    ], string='Preparation Status', default='not_prepared', compute='_compute_preparation_status', store=True)
    opening_status = fields.Selection([
        ('opened', 'Opened'),
        ('not_opened', 'Not Opened'),
    ], string='Tender Opening Status', default='not_opened', compute='_compute_opening_status', store=True)
    final_qty = fields.Float(string='Awarded Quantity', tracking=True)
    final_price = fields.Float(string='Awarded Price', tracking=True)
    noa_line_ids = fields.One2many('noa.line', 'tender_id', string='Noa Lines')
    bg_amount = fields.Float(string='Bank Guarantee Amount', tracking=True)
    pg_amount = fields.Float(string='Performance Guarantee Amount', tracking=True)
    apg_amount = fields.Float(string='Advance Performance Guarantee Amount', tracking=True)
    sale_order_ids = fields.One2many('sale.order', 'tender_id', string='Sale Orders')
    sale_order_count = fields.Integer(compute='_compute_sale_order_count', string='Sale Order Count')
    sold_status = fields.Selection([
        ('not_sold', 'Not Sold'),
        ('partially_sold', 'Partially Sold'),
        ('fully_sold', 'Fully Sold'),
    ], string='Sold Status', default='not_sold', compute='_compute_sold_status', store=True)
    total_sold_qty = fields.Float(string='Total Sold Quantity', compute='_compute_total_sold_qty', store=True)
    total_delivered_qty = fields.Float(string='Total Delivered Quantity', compute='_compute_total_delivered_qty',
                                       store=True)
    delivery_status = fields.Selection([
        ('not_delivered', 'Not Delivered'),
        ('partially_delivered', 'Partially Delivered'),
        ('fully_delivered', 'Fully Delivered'),
    ], string='Delivery Status', default='not_delivered', compute='_compute_delivery_status', store=True)

    total_delivery_schedule_percentage = fields.Float(string='Total Delivery Schedule Percentage',
                                             compute='_compute_total_delivery_schedule_percentage', store=True)
    last_delivery_date = fields.Date(string='Last Delivery Date', compute='_compute_last_delivery_date', store=True)
    warranty_period = fields.Integer(string='Warranty Period (In Years)', tracking=True)
    warranty_expire_date = fields.Date(string='Warranty Expire Date', compute='_compute_warranty_expire_date',
                                       store=True)
    noa_file = fields.Binary(string='NOA File', tracking=True)
    performance_certificate_date = fields.Date(string='Performance Certificate Date', tracking=True)
    performance_certificate = fields.Binary(string='Performance Certificate', tracking=True)
    completion_date = fields.Date(string='Completion Date', tracking=True)
    completion_certificate = fields.Binary(string='Completion Certificate', tracking=True)
    all_tenders_id = fields.Many2one('all.tenders', string='All Tender')
    upcoming_tender_id = fields.Many2one('upcoming.tender', string='Upcoming Tender')

    @api.depends('last_delivery_date', 'warranty_period')
    def _compute_warranty_expire_date(self):
        for rec in self:
            if rec.last_delivery_date and rec.warranty_period:
                rec.warranty_expire_date = rec.last_delivery_date + relativedelta(years=rec.warranty_period)
            else:
                rec.warranty_expire_date = False

    @api.depends('tender_delivery_schedule_ids', 'tender_delivery_schedule_ids.percentage')
    def _compute_total_delivery_schedule_percentage(self):
        for rec in self:
            if rec.tender_delivery_schedule_ids:
                total_percentage = sum(rec.tender_delivery_schedule_ids.mapped('percentage'))
                if total_percentage > 100:
                    raise UserError(
                        'Total Delivery Schedule Percentage cannot be greater than 100'
                    )
                rec.total_delivery_schedule_percentage = total_percentage
            else:
                rec.total_delivery_schedule_percentage = 0

    @api.depends('tender_delivery_schedule_ids.percentage', 'tender_delivery_schedule_ids.delivery_date')
    def _compute_last_delivery_date(self):
        for rec in self:
            delivery_schedules = rec.tender_delivery_schedule_ids.sorted(
                key=lambda l: l.delivery_date or fields.Date.context_today(self))
            cumulative_percentage = 0.0

            for line in delivery_schedules:
                cumulative_percentage += line.percentage
                last_date = line.delivery_date
                if cumulative_percentage >= 100:
                    rec.last_delivery_date = last_date
                    break
            else:
                rec.last_delivery_date = False

    @api.depends('total_delivered_qty', 'final_qty')
    def _compute_delivery_status(self):
        for rec in self:
            if rec.total_delivered_qty == rec.final_qty and rec.total_delivered_qty > 0 and rec.final_qty > 0:
                rec.delivery_status = 'fully_delivered'
            elif rec.total_delivered_qty > 0:
                rec.delivery_status = 'partially_delivered'
            else:
                rec.delivery_status = 'not_delivered'

    @api.depends('noa_line_ids', 'noa_line_ids.sold_qty')
    def _compute_total_sold_qty(self):
        for rec in self:
            rec.total_sold_qty = sum(rec.noa_line_ids.mapped('sold_qty')) if rec.noa_line_ids else 0

    @api.depends('noa_line_ids', 'noa_line_ids.delivered_qty')
    def _compute_total_delivered_qty(self):
        for rec in self:
            rec.total_delivered_qty = sum(rec.noa_line_ids.mapped('delivered_qty')) if rec.noa_line_ids else 0

    @api.depends('noa_line_ids', 'noa_line_ids.sold_qty', 'noa_line_ids.noa_qty')
    def _compute_sold_status(self):
        for rec in self:
            if rec.noa_line_ids:
                if sum(rec.noa_line_ids.mapped('sold_qty')) == sum(rec.noa_line_ids.mapped('noa_qty')):
                    rec.sold_status = 'fully_sold'
                elif sum(rec.noa_line_ids.mapped('sold_qty')) > 0:
                    rec.sold_status = 'partially_sold'
                else:
                    rec.sold_status = 'not_sold'
            else:
                rec.sold_status = 'not_sold'

    def create_sale_order(self):
        self.ensure_one()
        if not self.noa_line_ids:
            raise UserError(_("No Award Line found for creating Sale Order!"))

        if not self.client_id:
            raise UserError(_("Please select a Client!"))

        if not self.tender_delivery_schedule_ids:
            raise UserError(_("Please add at least one Delivery Schedule!"))

        sale_order = self.env['sale.order'].sudo().create({
            'partner_id': self.client_id.id,
            'tender_id': self.id,
            'is_tender_sale': True,
            'order_line': [(0, 0, {
                'product_id': line.product_id.id,
                'product_uom_qty': line.noa_qty,
                'noa_line_id': line.id
            }) for line in self.noa_line_ids],
            'sale_delivery_schedule_line_ids': [(0, 0, {
                'percentage': sched.percentage,
                'weeks': sched.weeks,
                'extension_weeks': sched.extension_weeks,
            }) for sched in self.tender_delivery_schedule_ids]
        })

        self.sale_order_ids = [(4, sale_order.id)]

    def _compute_sale_order_count(self):
        for rec in self:
            rec.sale_order_count = len(rec.sale_order_ids) if rec.sale_order_ids else 0

    def action_view_sale_order(self):
        self.ensure_one()
        return {
            'name': 'Sale Orders',
            'type': 'ir.actions.act_window',
            'view_mode': 'list,form',
            'res_model': 'sale.order',
            'domain': [('tender_id', '=', self.id)],
            'context': {'create': False, 'delete': False}
        }

    def action_tender_submit(self):
        for rec in self:
            rec.state = 'submitted'
            rec.message_post(body=_("Tender has been Submitted!"))

    @api.depends('tender_opening_ids')
    def _compute_tender_opening_count(self):
        for rec in self:
            rec.tender_opening_count = len(rec.tender_opening_ids) if rec.tender_opening_ids else 0

    @api.depends('tender_preparation_ids')
    def _compute_tender_preparation_count(self):
        for rec in self:
            rec.tender_preparation_count = len(rec.tender_preparation_ids) if rec.tender_preparation_ids else 0

    def action_view_tender_preparation(self):
        self.ensure_one()
        return {
            'name': 'Tender Preparation',
            'type': 'ir.actions.act_window',
            'view_mode': 'list,form',
            'res_model': 'tender.preparation',
            'domain': [('tender_id', '=', self.id)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    @api.depends('tender_preparation_ids')
    def _compute_preparation_status(self):
        for rec in self:
            if rec.tender_preparation_ids:
                rec.preparation_status = 'prepared'
            else:
                rec.preparation_status = 'not_prepared'

    @api.depends('tender_opening_ids')
    def _compute_opening_status(self):
        for rec in self:
            if rec.tender_opening_ids:
                rec.opening_status = 'opened'
            else:
                rec.opening_status = 'not_opened'

    def button_receive_noa(self):
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'noa.wizard',
            'target': 'new',
            'context': {
                'default_tender_id': self.id,
            }
        }

    def contact_mail_send(self):
        today = fields.Date.context_today(self)
        upcoming_deadline = today + timedelta(days=7)

        tenders_to_notify = self.sudo().search([
            ('state', '=', 'is_won'),
            ('contract_date', '!=', False),
            ('is_contract_sign_mail_sent', '=', False),
            ('contract_date', '<=', upcoming_deadline),
        ])

        for tender in tenders_to_notify:
            mail_template = self.env.ref('pasha_tender.contract_sign_mail_template')
            mail_template.send_mail(tender.id, force_send=True)
            tender.is_contract_sign_mail_sent = True

    def pg_mail_send(self):
        tenders_to_notify = self.sudo().search([
            ('state', '=', 'is_won'),
            ('performance_guarantee_count', '=', 0),
        ])
        for tender in tenders_to_notify:
            mail_template = self.env.ref('pasha_tender.pg_reminder_mail_template')
            mail_template.send_mail(tender.id, force_send=True)

    def warranty_expire_mail_send(self):
        today = fields.Date.context_today(self)
        tenders_to_notify = self.sudo().search([
            ('state', '=', 'is_won'),
            ('warranty_expire_date', '=', today),
        ])

        for tender in tenders_to_notify:
            mail_template = self.env.ref('pasha_tender.warranty_expire_mail_template')
            mail_template.send_mail(tender.id, force_send=True)

    @api.depends('adv_performance_guarantee_ids')
    def _compute_adv_performance_guarantee_count(self):
        for rec in self:
            rec.adv_performance_guarantee_count = len(rec.adv_performance_guarantee_ids) if rec.adv_performance_guarantee_ids else 0

    def action_view_adv_performance_guarantee(self):
        self.ensure_one()
        return {
            'name': 'Advance Performance Guarantees',
            'type': 'ir.actions.act_window',
            'view_mode': 'list,form',
            'res_model': 'advance.performance.guarantee',
            'domain': [('tender_id', '=', self.id)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    @api.depends('performance_guarantee_ids')
    def _compute_performance_guarantee_count(self):
        for rec in self:
            rec.performance_guarantee_count = len(rec.performance_guarantee_ids) if rec.performance_guarantee_ids else 0

    def action_view_performance_guarantee(self):
        self.ensure_one()
        return {
            'name': 'Performance Guarantees',
            'type': 'ir.actions.act_window',
            'view_mode': 'list,form',
            'res_model': 'performance.guarantee',
            'domain': [('tender_id', '=', self.id)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    @api.depends('bank_guarantee_ids')
    def _compute_bank_guarantee_count(self):
        for rec in self:
            rec.bank_guarantee_count = len(rec.bank_guarantee_ids) if rec.bank_guarantee_ids else 0

    def action_view_bank_guarantee(self):
        self.ensure_one()
        return {
            'name': 'Bank Guarantees',
            'type': 'ir.actions.act_window',
            'view_mode': 'list,form',
            'res_model': 'bank.guarantee',
            'domain': [('tender_id', '=', self.id)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def action_view_tender_opening(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Tender Opening',
            'res_model': 'tender.opening',
            'view_mode': 'list,form',
            'domain': [('tender_id', '=', self.id)],
            'context': {'create': False, 'delete': False}
        }

    def create_tender_opening(self):
        for rec in self:
            if rec.tender_opening_ids:
                raise ValidationError(_('You can not create more than one tender opening.'))
        return {
            'type': 'ir.actions.act_window',
            'name': 'Tender Opening',
            'view_mode': 'form',
            'res_model': 'tender.opening',
            'target': 'current',
            'context': {'default_tender_id': self.id},
        }

    @api.depends('tender_line_ids.quantity')
    def _compute_total_quantity(self):
        for rec in self:
            rec.total_quantity = sum([line.quantity for line in rec.tender_line_ids])

    @api.depends('tender_line_ids.estimated_total_cost')
    def _compute_estimated_total_cost_price(self):
        for rec in self:
            total_price = 0.0
            for line in rec.tender_line_ids:
                total_price += line.estimated_total_cost
            rec.estimated_total_cost_price = total_price

    @api.depends('tender_line_ids.actual_est_total_price')
    def _compute_actual_est_total_price(self):
        for rec in self:
            total_price = 0.0
            for line in rec.tender_line_ids:
                total_price += line.actual_est_total_price
            rec.actual_est_total_price = total_price

    @api.depends('joint_venture_ids')
    def _compute_joint_venture_count(self):
        for rec in self:
            joint_venture_count = len(rec.joint_venture_ids)
            if joint_venture_count > 0:
                rec.joint_venture_count = joint_venture_count
            else:
                rec.joint_venture_count = 0

    def action_view_joint_venture(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Joint Ventures'),
            'res_model': 'joint.venture',
            'target': 'current',
            'view_mode': 'list,form',
            'domain': [('tender_id', '=', self.id)],
        }

    @api.depends('event_ids')
    def _compute_event_count(self):
        for rec in self:
            event_count = len(rec.event_ids)
            if event_count > 0:
                rec.event_count = event_count
            else:
                rec.event_count = 0

    def action_view_calendar_event(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Events'),
            'res_model': 'calendar.event',
            'target': 'current',
            'view_mode': 'list,form',
            'domain': [('tender_id', '=', self.id)],
        }

    def generate_po(self):
        """Generate PO Wizard action"""
        tender_product_id = self.env.company.tender_product_id
        if not tender_product_id:
            raise ValidationError(_("Please select the tender product in the company settings."))

        for rec in self:
            if not rec.tender_price:
                raise ValidationError(_("Please select the tender price!"))

            if not rec.client_id:
                raise ValidationError(_("Please select the client!"))

        po_line = []
        po_line.extend([(0, 0, {
            'tender_ids': self.ids,
            'product_id': tender_product_id.product_variant_id.id,
            'product_qty': 1,
            'product_uom': tender_product_id.product_variant_id.uom_id.id
        })])

        """keep client in partner_id is selected items client_id is same as client_id"""
        client_ids = self.mapped('client_id')
        partner_id = client_ids[0].id if all(client_id == client_ids[0] for client_id in client_ids) else None

        return {
            'type': 'ir.actions.act_window',
            'name': _('Generate PO'),
            'res_model': 'purchase.order',
            'target': 'current',
            'view_mode': 'form',
            'context': {
                'default_partner_id': partner_id,
                'default_tender_ids': self.ids,
                "default_order_line": po_line,
                "default_all_money_requisitions_ids": [(6, 0, self.money_requisition_id.ids)],
            }
        }

    def action_view_purchase_order(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Purchase Order'),
            'res_model': 'purchase.order',
            'view_mode': 'list,form',
            'domain': [('tender_ids', 'in', self.ids)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def action_view_money_requisition(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            # 'name': _('Money Requisition'),
            'res_model': 'money.requisition',
            'view_mode': 'list,form',
            'domain': [('tender_ids', 'in', self.ids)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def generate_money_requisition(self):
        """Generate Money requisition action"""
        tender_product_id = self.env.company.tender_product_id
        if not tender_product_id:
            raise ValidationError(_("Please select the tender product in the settings!"))

        for rec in self:
            if not rec.tender_price:
                raise ValidationError(_("Please set the tender price!"))

            if not rec.tender_price:
                raise ValidationError(_("Please set the tender price!"))

        money_requisition_model = self.env['money.requisition']

        money_requisition = money_requisition_model.create([{
            'tender_ids': self.ids,
            'product_service_money_req_ids': [(0, 0, {
                'tender_ids': self.ids,
                'product_id': tender_product_id.product_variant_id.id,
                'product_qty': 1,
                'product_uom_id': tender_product_id.uom_id.id,
                'price_unit': sum([rec.tender_price for rec in self]),
            })],
        }])

        for rec in self:
            rec.money_requisition_id = money_requisition.id

        return {
            'type': 'ir.actions.act_window',
            # 'name': 'Money Requisition',
            'res_model': 'money.requisition',
            'view_mode': 'form',
            'res_id': money_requisition.id,
            'view_id': self.env.ref('misl_money_requisition.money_requisition_master_form').id,
            'domain': [('id', '=', money_requisition.id)],
            'target': 'main',
            'tag': 'reload'
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                requested_date = datetime.today().date()
                new_seq = self.env['ir.sequence'].next_by_code(self._name, requested_date) or '/'
                vals['name'] = new_seq
        return super(TenderFloating, self).create(vals_list)

    def action_purchased(self):
        for tender in self:
            tender.state = 'purchased'
            tender.message_post(body=_("Tender has been purchased."))

    def action_not_selected(self):
        for tender in self:
            tender.selection_state = 'not_selected'
            tender.message_post(body=_("Tender has been Not Selected."))

    def action_selected(self):
        for tender in self:
            tender.selection_state = 'selected'
            tender.message_post(body=_("Tender has been Selected."))

    def action_confirmed(self):
        for tender in self:
            if tender.state != 'draft':
                raise ValidationError(_("Only draft tenders can be confirmed."))
            if not tender.tender_line_ids:
                raise ValidationError(_("Tender must have at least one line."))
            tender.state = 'confirmed'
            tender.message_post(body=_("Tender has been Confirmed."))

    def action_cancel(self):
        for tender in self:
            tender.state = 'cancel'
            tender.message_post(body=_("Tender has been canceled."))


class TenderFloatingLine(models.Model):
    _name = 'tender.floating.line'
    _description = 'Tender Floating Line'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    tender_id = fields.Many2one('tender.floating', string='Tender', required=True, ondelete='cascade')
    product_id = fields.Many2one(comodel_name='product.product', string='Product', required=True, ondelete='restrict',
                                 tracking=True)
    description = fields.Text(string='Description')
    quantity = fields.Float(string='Quantity', tracking=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', related='product_id.uom_id', store=True)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, string='Currency',
                                  tracking=True)
    estimated_unit_cost = fields.Float(string='Estimated Unit Cost From APP/DPP/BOM', tracking=True)
    estimated_total_cost = fields.Float(string='Estimated Cost From APP/DPP/BOM', tracking=True)

    actual_est_unit_price = fields.Float(string='Actual Unit Price', tracking=True)
    actual_est_total_price = fields.Float(string='Actual Total Price', tracking=True)

    @api.onchange('quantity', 'estimated_unit_cost')
    def _onchange_estimated_total_cost(self):
        for rec in self:
            if rec.quantity and rec.estimated_unit_cost:
                rec.estimated_total_cost = rec.quantity * rec.estimated_unit_cost
            else:
                rec.estimated_total_cost = 0.0

    @api.onchange('quantity', 'actual_est_unit_price')
    def _onchange_actual_est_total_price(self):
        for rec in self:
            if rec.quantity and rec.actual_est_unit_price:
                rec.actual_est_total_price = rec.quantity * rec.actual_est_unit_price
            else:
                rec.actual_est_total_price = 0.0


class TenderDeliverySchedule(models.Model):
    _name = 'tender.delivery.schedule'
    _description = 'Tender Delivery Schedule'

    tender_id = fields.Many2one('tender.floating', string='Tender', ondelete='cascade')
    percentage = fields.Float(string='Percentage (%)')
    weeks = fields.Float(string='Weeks')
    delivery_date = fields.Date(string='Delivery Date', compute='_compute_delivery_date', store=True)
    extension_weeks = fields.Float(string='Extension Weeks')
    extended_date = fields.Date(string='Extended Date', compute='_compute_extended_date', store=True)

    @api.depends('extension_weeks', 'delivery_date')
    def _compute_extended_date(self):
        for rec in self:
            if rec.delivery_date and rec.extension_weeks:
                rec.extended_date = rec.delivery_date + timedelta(weeks=rec.extension_weeks)
            else:
                rec.extended_date = False


    @api.depends('weeks', 'tender_id.contract_date')
    def _compute_delivery_date(self):
        for rec in self:
            if rec.tender_id.contract_date and rec.weeks:
                rec.delivery_date = rec.tender_id.contract_date + timedelta(weeks=rec.weeks)
            else:
                rec.delivery_date = False

    @api.constrains('weeks')
    def _check_weeks(self):
        for rec in self:
            if rec.weeks < 0:
                raise ValidationError(_("Weeks cannot be negative!"))

    @api.constrains('percentage')
    def _check_percentage(self):
        for rec in self:
            if rec.percentage < 0:
                raise ValidationError(_("Percentage cannot be negative!"))


class NOALineWizard(models.Model):
    _name = "noa.line"
    _description = "Noa Line Wizard"

    tender_id = fields.Many2one('tender.floating', string='Tender')
    product_id = fields.Many2one('product.product', string='Product')
    noa_qty = fields.Float(string='Quantity')
    noa_price = fields.Float(string='Price')
    sold_qty = fields.Float(string='Sold Quantity')
    delivered_qty = fields.Float(string='Delivered Quantity', compute='_compute_delivered_qty', store=True)
    total_amount = fields.Float(string='Total Amount (Sale)')
    sale_order_line_ids = fields.One2many('sale.order.line', 'noa_line_id', string='Sale Order Lines')

    @api.depends('sale_order_line_ids', 'sale_order_line_ids.qty_delivered')
    def _compute_delivered_qty(self):
        for rec in self:
            rec.delivered_qty = sum(rec.sale_order_line_ids.mapped('qty_delivered')) if rec.sale_order_line_ids else 0
