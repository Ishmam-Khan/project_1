
from odoo import api,models,fields,_

class InheritedAccountJournal(models.Model):
    _inherit = 'account.journal'

    is_local_purchase = fields.Boolean(string="Is Local Purchase", default=False)

