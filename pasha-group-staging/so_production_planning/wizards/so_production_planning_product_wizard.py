import calendar
from datetime import date
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError

class ProductionPlanningProductWizard(models.Model):
    _name = 'so.production.planning.product.wizard'
    _description = 'Production Planning Product Lines Wizard'

    so_planning_id = fields.Many2one('so.production.planning', string='Manufacturing Planning Reference')
    so_planning_line_id = fields.Many2one('so.production.planning.product', string='Planning Line Reference', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product')
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    quantity = fields.Float(string='Planned Quantity',default=1.0)

    date_from = fields.Date(string='From Date')
    date_to = fields.Date(string='To Date')

    def _get_last_day_of_month(self, date_obj):
        """Utility: return last date of month for given date."""
        last_day = calendar.monthrange(date_obj.year, date_obj.month)[1]
        return date(date_obj.year, date_obj.month, last_day)

    @api.onchange('so_planning_id', 'date_from')
    def onchange_date_from(self):
        if self.so_planning_id and self.date_from:
            self.date_to = self._get_last_day_of_month(self.date_from)

    @api.onchange('date_from', 'date_to')
    def onchange_date_to(self):
        max_date_to = self._get_last_day_of_month(self.date_from)
        if self.date_to > max_date_to:
            raise ValidationError(
                _("The 'To Date' cannot be greater than the last day of the month (%s).") % max_date_to.strftime(
                    '%Y-%m-%d')
            )

    def action_confirm_plan(self):
        self.ensure_one()
        self.env['so.production.planning.line'].create([{
            'from_date': self.date_from,
            'to_date': self.date_to,
            'planning_id': self.so_planning_id.id,
            'product_id': self.product_id.id,
            'target_quantity': self.quantity,
        }])