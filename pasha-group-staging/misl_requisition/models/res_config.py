
# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    module_misl_requisition_sale_order = fields.Boolean("Create Requisition from Sales Order")
    module_misl_requisition_mo = fields.Boolean("Use Requisition for Manufacturing Order")
    module_misl_requisition_bill = fields.Boolean("Use Requisition for Vendor Bill Register Payment")
    visible_inventory_requisition = fields.Boolean(
        string="Enable Inventory Requisition",
        config_parameter='misl_requisition.visible_inventory_requisition'
    )

    # Module installation from settings(for MISL/MAH purposes)
    install_misl_money_requisition = fields.Boolean(
        string="Enable Money Requisition",
    )

    @api.model
    def get_values(self):
        res = super().get_values()
        module = self.env['ir.module.module'].sudo().search(
            [('name', '=', 'misl_money_requisition')],
            limit=1
        )
        # Show as checked only if truly installed or to upgrade
        res.update({
            'install_misl_money_requisition': module.state in ['installed', 'to upgrade'] if module else False,
        })
        return res

    @api.model
    def set_values(self):
        super().set_values()
        module_obj = self.env['ir.module.module'].sudo()
        module = module_obj.search([('name', '=', 'misl_money_requisition')],  limit=1)

        if self.install_misl_money_requisition:
            if module and module.state not in ['installed', 'to upgrade']:
                module.sudo().button_immediate_install()
        else:
            if module.state in ['installed', 'to upgrade']:
                module.button_immediate_uninstall()

    @api.model
    def set_values(self):
        res = super().set_values()
        self.env['ir.ui.menu'].toggle_menu_visibility()
        return res


class IrUiMenu(models.Model):
    _inherit = 'ir.ui.menu'

    @api.model
    def toggle_menu_visibility(self):
        param = self.env['ir.config_parameter'].sudo().get_param('misl_requisition.visible_inventory_requisition')
        menu = self.env.ref('misl_requisition.requisition_inventory_type')
        if menu:
            menu.write({'active': param == 'True'})