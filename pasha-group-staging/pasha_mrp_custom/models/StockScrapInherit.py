from odoo import models, fields, api, _
from odoo.exceptions import UserError


class StockScrap(models.Model):
    _inherit = 'stock.scrap'


    action_type = fields.Selection([
        ('move_to_scrap', 'Move to Scrap Location'),
        ('inventory_loss', 'Inventory Loss')],
        string='Action Type',
        default='move_to_scrap',
        required=True)

    warehouse_id = fields.Many2one(
        'stock.warehouse', 'Warehouse',
        compute='_compute_warehouse', store=True,
        help="Technical field to determine the warehouse from the location")

    production_id = fields.Many2one(
        'mrp.production',
        string='Manufacturing Order',
        readonly=True,
    )

    reproduction_mo_id = fields.Many2one(
        'mrp.production',
        string='Reproduction MO',
        readonly=True
    )

    @api.depends('location_id')
    def _compute_warehouse(self):
        for scrap in self:
            scrap.warehouse_id = self.env['stock.warehouse'].search([
                ('id', '=', scrap.location_id.warehouse_id.id),
                ('company_id', '=', scrap.company_id.id)
            ], limit=1)

    def _get_warehouse_scrap_location(self):
        """Get or create the scrap location for the warehouse"""
        self.ensure_one()
        if not self.warehouse_id:
            return False

        # Find existing scrap location
        scrap_location = self.env['stock.location'].search([
            ('usage', '=', 'internal'),
            ('scrap_location', '=', True),
            ('location_id', '=', self.warehouse_id.view_location_id.id),
            ('company_id', '=', self.company_id.id)
        ], limit=1)

        # if not scrap_location:
        #     # Create new scrap location if none exists
        #     scrap_location = self.env['stock.location'].create({
        #         'name': _('Scrap'),
        #         'usage': 'internal',
        #         'location_id': self.warehouse_id.view_location_id.id,
        #         'company_id': self.company_id.id,
        #         'scrap_location': True,
        #     })
        #     self.warehouse_id.scrap_location_id = scrap_location

        return scrap_location

    def _get_warehouse_inventory_location(self):
        """Get or create the inventory adjustment location for the warehouse"""
        self.ensure_one()
        if not self.warehouse_id:
            return False

        # Find existing inventory location
        inventory_location = self.env['stock.location'].search([
            ('usage', '=', 'inventory'),
            ('location_id', '=', self.warehouse_id.view_location_id.id),
            ('company_id', '=', self.company_id.id)
        ], limit=1)

        # if not inventory_location:
        #     # Create new inventory location if none exists
        #     inventory_location = self.env['stock.location'].create({
        #         'name': _('Inventory Adjustment'),
        #         'usage': 'inventory',
        #         'location_id': self.warehouse_id.view_location_id.id,
        #         'company_id': self.company_id.id,
        #     })

        return inventory_location

    @api.onchange('action_type')
    def _onchange_action_type(self):
        for scrap in self:
            if scrap.action_type == 'move_to_scrap':
                scrap.scrap_location_id = scrap._get_warehouse_scrap_location()
            elif scrap.action_type == 'inventory_loss':
                scrap.scrap_location_id = scrap._get_warehouse_inventory_location()

    def _prepare_move_values(self):
        vals = super()._prepare_move_values()
        vals['location_dest_id'] = self.scrap_location_id.id
        return vals

    def action_reproduce(self):
        """Create a new MO linked to the parent MO"""
        self.ensure_one()

        if not self.production_id:
            raise UserError(_("This scrap is not linked to a Manufacturing Order."))

        if not self.product_id or not self.scrap_qty:
            raise UserError(_("Please set a product and quantity to reproduce."))

        # Create new MO based on parent MO
        new_mo = self.production_id.copy({
            'product_qty': self.scrap_qty,
            'parent_mo_id': self.production_id.id,
            'origin': f"Reproduction of {self.production_id.name}",
            'move_raw_ids': False,  # Will be created on confirmation
        })

        # Link the scrap to the new MO
        self.reproduction_mo_id = new_mo.id

        # Confirm the new MO
        new_mo.action_confirm()

        # Return view of the new MO
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'mrp.production',
            'view_mode': 'form',
            'res_id': new_mo.id,
            'target': 'current',
            'context': {'form_view_initial_mode': 'edit'},
        }

    def action_scrap_and_reproduce(self):
        """First perform the scrap, then reproduce"""
        self.ensure_one()
        self.action_validate()  # Perform scrap
        return self.action_reproduce()  # Create reproduction MO
