from odoo import api, fields, models

class Stage(models.Model):
    """ Model for case stages. This models the main stages of a document
        management flow. Main CRM objects (leads, opportunities, project
        issues, ...) will now use only stages, instead of state and stages.
        Stages are for example used to display the kanban view of records.
    """
    _name = "sales.stage"
    _description = "Sales Order Stages"
    _rec_name = 'name'
    _order = "sequence, name, id"


    name = fields.Char('Stage Name', required=True, translate=True)
    sequence = fields.Integer('Sequence', default=1, help="Used to order stages. Lower is better.")
    is_costing = fields.Boolean('Costing Stage?')
    is_negotiation = fields.Boolean('Negotiation Stage?')
    is_offering = fields.Boolean('Offer Stage?')
    user_ids = fields.Many2many('res.users', string='Users')
    requirements = fields.Text('Requirements', help="Enter here the internal requirements for this stage (ex: Offer sent to customer). It will appear as a tooltip over the stage's name.")
