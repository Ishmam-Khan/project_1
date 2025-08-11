from odoo import fields, models, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _

class InheritedStockPicking(models.Model):
    _inherit = 'stock.picking'

    # primary inspection page data
    date = fields.Datetime(string='Date', default=lambda self: fields.Datetime.now(),
                           help='Primary Inspection Date')
    name_of_inspector = fields.Char(string="Inspector Name")
    name_of_organization = fields.Char(string="Organization Name")
    description = fields.Char(string="Description")

    attachment_name = fields.Char(string='Attachment Document name')

    _sql_constraints = [
        (
            'attachment_name_uniq', 'unique (attachment_name)', 'The Attachment Document name must be unique !',
         ),
        (
            'secondary_attachment_name_uniq', 'unique (secondary_attachment_name)',
            'The Attachment Document name must be unique !'
        ),
    ]
    attachment_ids = fields.One2many('ir.attachment', 'uploaded_doc_id',
                                     string="Attached documents", copy=True)
    secondary_attachment_ids = fields.One2many('ir.attachment', 'uploaded_secondary_doc_id',
                                     string="Attached Secondary documents", copy=True)

    def action_upload_file(self):
        attachment_obj = self.env['ir.attachment']
        secondary_attachment_obj = self.env['ir.attachment']
        if self.attachment_ids:
            attachment_obj.create([{
                'name': self.attachment_name or self.name,
                'type': 'binary',
                'datas': self.attachment_ids,
                'res_model': 'document.upload',
                'res_id': self.id,
            }])

        if self.secondary_attachment_ids:
            secondary_attachment_obj.create([{
                'name': self.secondary_attachment_name or self.name,
                'type': 'binary',
                'datas': self.secondary_attachment_ids,
                'res_model': 'document.upload',
                'res_id': self.id,
            }])


    delivery_status = fields.Selection(
        [
            ('pass', 'Pass'),
            ('fail', 'Fail'),
        ], string='Primary Delivery Status'
    )

    # secondary inspection data:
    secondary_inspection_date = fields.Datetime(string='Secondary Inspection Date', default=lambda self: fields.Datetime.now(),
                                                help='This id for Secondary Inspection Date')
    secondary_inspector_name = fields.Char(string="Secondary Inspector Name")
    secondary_inspect_organization = fields.Char(string="Secondary Organization Name")
    secondary_inspection_description = fields.Char(string="Secondary Description")

    secondary_attachment_name = fields.Char(string='Secondary Attachment Document name')
    secondary_delivery_status = fields.Selection(
        [
            ('pass', 'Pass'),
            ('fail', 'Fail'),
        ], string='Secondary Delivery Status'
    )

class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    uploaded_doc_id = fields.Many2one('stock.picking', string='Attaches')
    uploaded_secondary_doc_id = fields.Many2one('stock.picking', string='Secondary Attaches')
