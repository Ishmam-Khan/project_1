from odoo import models, fields, api, _
from odoo.exceptions import UserError

class SaleOrderCreateProjectWizard(models.TransientModel):
    _name = 'sale.order.create.project.wizard'
    _description = 'Create Project for Sales Order'

    sale_order_id = fields.Many2one('sale.order', string='Sales Order', required=True, readonly=True)
    name = fields.Char(string='Project Name', required=True)
    date_start = fields.Date(string='Start Date')
    date_end = fields.Date(string='End Date')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_id = self.env.context.get('active_id')
        if active_id:
            sale_order = self.env['sale.order'].browse(active_id)
            res.update({
                'sale_order_id': sale_order.id,
                'name': f"{sale_order.partner_id.name} - {sale_order.name}",
                'company_id': sale_order.company_id.id,
            })
        return res

    def action_create_project(self):
        self.ensure_one()
        if not self.sale_order_id.partner_id:
            raise UserError(_("Customer is required on the Sales Order."))

        # Check for existing project with the same name
        existing_project = self.env['project.project'].search([
            ('name', '=', self.name),
            ('company_id', '=', self.company_id.id)
        ], limit=1)

        if existing_project:
            self.sale_order_id.project_id = existing_project
        else:
            # Create project with analytic account
            project_vals = {
                'name': self.name,
                'partner_id': self.sale_order_id.partner_id.id,
                'date_start': self.date_start,
                'date': self.date_end,
                'allow_billable': True,
                'company_id': self.company_id.id,
            }
            project = self.env['project.project'].create(project_vals)
            self.sale_order_id.project_id = project
        self.sale_order_id.is_project_created = True

        return {'type': 'ir.actions.act_window_close'}