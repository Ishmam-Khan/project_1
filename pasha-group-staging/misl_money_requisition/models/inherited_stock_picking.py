from odoo import api,models,fields,_

class StockPicking(models.Model):
    _inherit = 'stock.picking'
    # _description = 'Inherited Transfer Money Requisition appearance on Stock Picking/Transfer Form View'

    money_requisitions_ids = fields.Many2many(
        'money.requisition',
        string='Money Requisitions',
        compute='_compute_money_requisition_ids',
        store=False
    )

    def _compute_money_requisition_ids(self):
        for rec in self:
            if rec.purchase_id and rec.purchase_id.all_money_requisitions_ids:
                rec.money_requisitions_ids = rec.purchase_id.all_money_requisitions_ids
            else:
                rec.money_requisitions_ids = False
