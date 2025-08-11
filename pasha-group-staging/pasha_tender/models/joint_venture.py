from datetime import datetime
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class JointVenture(models.Model):
    _name = 'joint.venture'
    _description = 'Joint Venture/Partner Information'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Reference', default="New", required=True)
    tender_id = fields.Many2one('tender.floating', string='Tender Reference', required=True,
                                domain="['|', ('selection_state', '!=', 'not_selected'), ('state', '!=', 'cancel')]")
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    user_id = fields.Many2one('res.users', string='Created By', default=lambda self: self.env.user,
                              tracking=True)
    jv_company_id = fields.Many2one('res.partner', domain=[('is_joint_venture', '=', True)],
                                    string='Joint Venture Company')
    project_name = fields.Char('Project Name')
    address = fields.Text('Address')
    contact_info = fields.Text('Contact Information')
    work_sharing = fields.Float('Work Sharing Percentage')
    terms_conditions = fields.Html('Terms and Conditions')
    profit_sharing = fields.Float('Profit Sharing Percentage')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('cancel', 'Cancel')],
        default='draft',
        string='Status',
        tracking=True
    )
    jv_venture_line_ids = fields.One2many(
        'joint.venture.line', 'joint_venture_id', string='Joint Venture Lines')

    @api.onchange('jv_company_id')
    def _onchange_address_and_contact_info(self):
        """Get address and contact information from the selected joint venture company."""
        for rec in self:
            if rec.jv_company_id:
                # Get address from the selected joint venture company
                address = ""
                if rec.jv_company_id.street:
                    address += f"{rec.jv_company_id.street}, "
                if rec.jv_company_id.street2:
                        address += f"{rec.jv_company_id.street2}, "
                if rec.jv_company_id.city:
                        address += f"{rec.jv_company_id.city}, "
                if rec.jv_company_id.state_id:
                        address += f"{rec.jv_company_id.state_id.name}, "
                if rec.jv_company_id.zip:
                        address += f"{rec.jv_company_id.zip}, "
                if rec.jv_company_id.country_id:
                    address += f"{rec.jv_company_id.country_id.name}"
                rec.address = address

                # Get contact information from the selected joint venture company
                contact_info = ""
                if rec.jv_company_id.phone:
                    contact_info += f"Phone: {rec.jv_company_id.phone}"
                if rec.jv_company_id.email:
                    contact_info += f"\nEmail: {rec.jv_company_id.email}"
                rec.contact_info = contact_info


    @api.onchange('tender_id')
    def _onchange_jv_venture_line_ids(self):
        td_line = []
        for rec in self:
            # Set default values for jv_venture_line_ids None
            rec.jv_venture_line_ids = None
            tender_obj = rec.tender_id

            td_line.extend([(0, 0, {
                'product_id': tenter_line.product_id.id,
                'quantity': tenter_line.quantity,
                'estimated_total_cost': tenter_line.estimated_total_cost,
                'actual_est_total_price': tenter_line.actual_est_total_price,
            }) for tenter_line in tender_obj.tender_line_ids])

            rec.jv_venture_line_ids = td_line


    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Check Joint Venture line
            jv_venture_line_ids = vals.get('jv_venture_line_ids', [])
            if not jv_venture_line_ids:
                raise ValidationError(_("Please provide at least one Joint Venture Line."))

            # create jv Reference
            if vals.get('name', _("New")) == _("New"):
                requested_date = datetime.today().date()
                new_seq = self.env['ir.sequence'].next_by_code('joint.venture', requested_date) or '/'
                vals['name'] = new_seq
        return super(JointVenture, self).create(vals_list)

    def action_done(self):
        self.write({'state': 'confirmed'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

    @api.onchange('tender_id')
    def onchange_tender_id(self):
        for rec in self:
            if rec.tender_id:
                rec.project_name = rec.tender_id.pe_name


class JointVentureLine(models.Model):
    _name = 'joint.venture.line'
    _description = 'Joint Venture/Partner Information Line'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    joint_venture_id = fields.Many2one('joint.venture', string='Joint Venture')
    product_id = fields.Many2one(comodel_name='product.product', string='Product', ondelete='restrict', tracking=True)
    quantity = fields.Float(string='Quantity', tracking=True)
    estimated_total_cost = fields.Float(string='Estimated Cost From APP/DPP/BOM', tracking=True)
    actual_est_total_price = fields.Float(string='Actual Estimated Total Price', tracking=True)
    sharing_type = fields.Selection([
        ('quantity', 'Quantity'),
        ('value', 'Value')
    ], string='Sharing Type', default='quantity')
    ws_quantity = fields.Float(string='Work Sharing Quantity', tracking=True)
    value = fields.Float(string='Value', tracking=True)

    @api.onchange('ws_quantity')
    def onchange_ws_quantity(self):
        for rec in self:
            if rec.ws_quantity > rec.quantity:
                raise ValidationError(_("Work Sharing Quantity cannot be greater than Quantity."))
