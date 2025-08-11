from odoo import models, fields, api

class MilkInventory(models.Model):
    _name = 'milk.inventory'
    _description = 'Milk Inventory'
    _rec_name = 'name'

    name = fields.Char(string="Inventory Number", required=True, copy=False, readonly=True, index=True, default='New')
    daily_milk_sheet_ids = fields.Many2many('daily.milk.sheet', string="Daily Milk Sheet")
    date = fields.Date(string="Date", required=True)
    warehouse_id = fields.Many2one('stock.warehouse', string="Warehouse")
    location_id = fields.Many2one('stock.location', string="Location")
    product_id = fields.Many2one('product.product', string="Product", required=True)
    user_id = fields.Many2one('res.users', string="User", default=lambda self: self.env.user)
    company_id = fields.Many2one('res.company', string="Company", default=lambda self: self.env.company)

    line_ids = fields.One2many('milk.inventory.line', 'inventory_id', string="Lines")
    milk_grand_total = fields.Float(string="Milk Grand Total", compute='_compute_total', store=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
        ('cancel', 'Cancel')
    ], default='draft', string="Status")

    show_button_process = fields.Boolean(compute="_compute_show_buttons", store=False)
    show_button_done = fields.Boolean(compute="_compute_show_buttons", store=False)
    show_button_cancel = fields.Boolean(compute="_compute_show_buttons", store=False)

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('milk.inventory') or 'New'
        return super(MilkInventory, self).create(vals)

    @api.depends('line_ids.full_total')
    def _compute_total(self):
        for rec in self:
            rec.milk_grand_total = sum(line.full_total for line in rec.line_ids)

    @api.depends('state')
    def _compute_show_buttons(self):
        for rec in self:
            rec.show_button_process = rec.state == 'draft'
            rec.show_button_done = rec.state == 'in_progress'
            rec.show_button_cancel = rec.state not in ('cancel', 'done')

    def action_process(self):
        for rec in self:
            rec.state = 'in_progress'

    def action_done(self):
        for rec in self:
            rec.state = 'done'

    def action_cancel(self):
        for rec in self:
            rec.state = 'cancel'


    @api.onchange('daily_milk_sheet_ids')
    def _onchange_daily_milk_sheet_ids(self):
        """Auto-populate inventory lines from selected daily milk sheets without duplication."""
        if self.daily_milk_sheet_ids:
            # Clear existing lines
            self.line_ids = [(5, 0, 0)]

            # Fetch all related milk records for selected sheets
            all_records = self.env['animal.milk.record'].search([
                ('sheet_id', 'in', self.daily_milk_sheet_ids.ids)
            ])

            # Generate new inventory lines
            self.line_ids = [(0, 0, {
                'record_id': record.id,
            }) for record in all_records]
        else:
            # Clear lines if no sheets are selected
            self.line_ids = [(5, 0, 0)]


class MilkInventoryLine(models.Model):
    _name = 'milk.inventory.line'
    _description = 'Milk Inventory Line'

    inventory_id = fields.Many2one('milk.inventory', string="Inventory", required=True, ondelete='cascade')
    record_id = fields.Many2one('animal.milk.record', string="Milk Record")
    # Get animal from inventory line
    animal_id = fields.Many2one(
        'dairy.farm.animal',
        string="Animal",
        related='record_id.animal_id',
        store=True,
        readonly=True
    )
    am_total = fields.Float(
        string="AM Milk",
        related='record_id.am_qty',
        store=True,
        readonly=True
    )
    noon_total = fields.Float(
        string="Noon Milk",
        related='record_id.noon_qty',
        store=True,
        readonly=True
    )
    pm_total = fields.Float(
        string="PM Milk",
        related='record_id.pm_qty',
        store=True,
        readonly=True
    )
    full_total = fields.Float(
        string="Total Milk",
        related='record_id.total_qty',
        store=True,
        readonly=True
    )

    # Get Unit
    unit = fields.Selection(
        [('l', 'Liter')],
        string="Unit",
        related='record_id.unit',
        store=True,
        readonly=True
    )

    # animal_id = fields.Many2one('dairy.farm.animal', string="Animal Name", required=True)
    # am_total = fields.Float(string="AM Milk")

    # noon_total = fields.Float(string="Noon Milk")
    # pm_total = fields.Float(string="PM Milk")
    # full_total = fields.Float(string="Full Total", compute='_compute_full_total', store=True)
    # unit = fields.Selection([('l', 'Liter')], default='l', string="Unit")

    @api.depends('am_total', 'noon_total', 'pm_total')
    def _compute_full_total(self):
        for line in self:
            line.full_total = (line.am_total or 0.0) + (line.noon_total or 0.0) + (line.pm_total or 0.0)


