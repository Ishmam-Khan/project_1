from odoo import models, fields, api
from odoo.exceptions import UserError

class InventoryAdjustment(models.Model):
    _name = 'inventory.adjustment'
    _description = 'Inventory Adjustment'

    name = fields.Char(string="Reference", default="New", readonly=True)
    line_ids = fields.One2many('inventory.adjustment.line', 'adjustment_id', string="Product Lines")
    account_move_id = fields.Many2one('account.move', string="Journal Entry", readonly=True, copy=False)

    location_from_id = fields.Many2one(
        'stock.location', string="From Location",
        required=True, domain=[('usage', '=', 'internal')]
    )
    location_to_id = fields.Many2one(
        'stock.location', string="To Location",
        required=True, domain=[('usage', '=', 'internal')]
    )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('done', 'Confirmed'),
        ('cancel', 'Cancelled'),
        ('return', 'Returned'),
    ], default='draft', string="Status", readonly=True)

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('inventory.adjustment') or 'New'
        return super().create(vals)

    def action_approve(self):
        for record in self:
            if record.state != 'draft':
                raise UserError("Only draft records can be approved.")
            if not record.line_ids:
                raise UserError("You must add at least one product line before approval.")
            record.state = 'approved'

    def action_cancel(self):
        for record in self:
            if record.state == 'cancel':
                raise UserError("Record is already cancelled.")
            if record.state == 'done':
                raise UserError("You cannot cancel a confirmed (done) adjustment.")
            record.state = 'cancel'

    def action_return(self):
        StockMove = self.env['stock.move']
        StockMoveLine = self.env['stock.move.line']

        for record in self:
            if record.state != 'done':
                raise UserError("Only confirmed records can be returned.")

            for line in record.line_ids:
                move = StockMove.create({
                    'name': f"INV-RETURN: {line.product_id.display_name}",
                    'product_id': line.product_id.id,
                    'product_uom': line.product_id.uom_id.id,
                    'product_uom_qty': line.quantity,
                    'location_id': record.location_to_id.id,
                    'location_dest_id': record.location_from_id.id,
                    'state': 'draft',
                })

                move._action_confirm()
                move._action_assign()

                StockMoveLine.create({
                    'move_id': move.id,
                    'product_id': line.product_id.id,
                    'product_uom_id': line.product_id.uom_id.id,
                    'qty_done': line.quantity,
                    'location_id': record.location_to_id.id,
                    'location_dest_id': record.location_from_id.id,
                })

                move._action_done()

            record.state = 'return'

    def action_confirm(self):
        StockMove = self.env['stock.move']
        StockMoveLine = self.env['stock.move.line']
        AccountMove = self.env['account.move']

        for record in self:
            if record.state != 'approved':
                raise UserError("Only approved records can be confirmed.")

            if record.location_from_id == record.location_to_id:
                raise UserError("Source and destination locations must be different.")

            if not record.line_ids:
                raise UserError("There must be at least one product line to confirm.")

            journal = self.env['account.journal'].search([('type', '=', 'general')], limit=1)
            if not journal or not journal.default_account_id:
                raise UserError("Please configure a journal with a default account.")

            move_lines = []

            for line in record.line_ids:
                move = StockMove.create({
                    'name': f"INV-ADJ: {line.product_id.display_name}",
                    'product_id': line.product_id.id,
                    'product_uom': line.product_id.uom_id.id,
                    'product_uom_qty': line.quantity,
                    'location_id': record.location_from_id.id,
                    'location_dest_id': record.location_to_id.id,
                    'state': 'draft',
                })

                move._action_confirm()
                move._action_assign()

                StockMoveLine.create({
                    'move_id': move.id,
                    'product_id': line.product_id.id,
                    'product_uom_id': line.product_uom_id.id,
                    'qty_done': line.quantity,
                    'location_id': record.location_from_id.id,
                    'location_dest_id': record.location_to_id.id,
                })

                move._action_done()

                product = line.product_id
                amount = line.amount

                # Get accounts
                debit_account = product.categ_id.property_stock_valuation_account_id
                credit_account = journal.default_account_id

                if not debit_account or not credit_account:
                    raise UserError(f"Please configure valuation and journal accounts for {product.display_name}.")

                # Create accounting lines
                move_lines += [
                    (0, 0, {
                        'name': f"{product.display_name} Adjustment",
                        'product_id': product.id,
                        'account_id': debit_account.id,
                        'debit': amount,
                        'credit': 0.0,
                    }),
                    (0, 0, {
                        'name': f"{product.display_name} Adjustment",
                        'product_id': product.id,
                        'account_id': credit_account.id,
                        'debit': 0.0,
                        'credit': amount,
                    }),
                ]

            if move_lines:
                account_move = AccountMove.create({
                    'ref': record.name,
                    'journal_id': journal.id,
                    'line_ids': move_lines,
                })
                account_move.action_post()
                record.account_move_id = account_move.id

            record.state = 'done'


class InventoryAdjustmentLine(models.Model):
    _name = 'inventory.adjustment.line'
    _description = 'Inventory Adjustment Line'

    adjustment_id = fields.Many2one(
        'inventory.adjustment',
        string="Inventory Adjustment",
        required=True,
        ondelete='cascade'
    )

    product_id = fields.Many2one(
        'product.product',
        string="Product",
        required=True
    )

    product_uom_id = fields.Many2one(
        'uom.uom',
        string="Unit of Measure",
        compute='_compute_product_uom',
        store=True,
        readonly=True
    )

    quantity = fields.Float(
        string="Quantity",
        required=True
    )

    unit_price = fields.Float(
        string="Unit Price",
        related='product_id.lst_price',
        store=True,
        readonly=True
    )

    amount = fields.Monetary(
        string="Amount",
        compute="_compute_amount",
        store=True
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
        required=True
    )

    @api.depends('product_id')
    def _compute_product_uom(self):
        for line in self:
            line.product_uom_id = line.product_id.uom_id if line.product_id else False

    @api.depends('quantity', 'unit_price')
    def _compute_amount(self):
        for line in self:
            line.amount = line.quantity * line.unit_price
