from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
from datetime import datetime


class StockPicking(models.Model):
    _inherit = "stock.picking"

    lc_id = fields.Many2one(
        related="purchase_id.lc_id", store=False, readonly=True
    )

    def button_validate(self):
        # Filter records where the related L/C state is not done and raise an error
        if any(picking.lc_id and picking.lc_id.state != "done" for picking in self):
            raise ValidationError(_("L/C is not completed yet."))

        # Proceed with the normal validation process
        return super(StockPicking, self).button_validate()