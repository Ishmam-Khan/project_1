from odoo import api, models
from collections import defaultdict

class CustomOfferQuotation(models.AbstractModel):
    _name = 'report.pasha_private_sale.sales_quotation'
    _description = 'Custom Offer Quotation Report'

    def _get_report_values(self, docids, data=None):
        docs = self.env['sale.order'].browse(docids)
        section_lines = defaultdict(list)
        for line in docs.order_line:
            section_lines[line.part_section].append(line)

        part_wise_descriptions = {}
        descriptions = self.env['quotation.selection.description'].search([
            ('sale_order_id', 'in', docids)
        ])
        for part_key in section_lines.keys():
            part_wise_descriptions[part_key] = descriptions.filtered(
                lambda d: d.part_section == part_key
            )
        part_descriptions = {
            part_key: descs[0].description if descs else ''
            for part_key, descs in part_wise_descriptions.items()
        }
        # Calculate subtotal for each part
        part_subtotals = {
            part_key: sum(line.price_subtotal for line in lines)
            for part_key, lines in section_lines.items()
        }

        lines_with_tech_or_raw = [
            line for line in docs.order_line
            if line.product_id.technical_description
               or line.product_id.raw_material_ids
        ]

        grouped_products = []
        serial = 1
        for line in lines_with_tech_or_raw:
            raw_materials = line.product_id.raw_material_ids
            incoming = raw_materials.filtered(lambda l: l.row_material_type == 'Incoming')
            outgoing = raw_materials.filtered(lambda l: l.row_material_type == 'Outgoing')
            none_type = raw_materials.filtered(lambda l: not l.row_material_type)
            has_raw_material = bool(incoming or outgoing or none_type)
            grouped_products.append({
                'serial': serial,
                'technical_specification': line.product_id.technical_description,
                'incoming_raw_materials': incoming,
                'outgoing_raw_materials': outgoing,
                'none_type': none_type,
                'has_raw_material': has_raw_material,

            })
            serial += 1

        print("Grouped Products:", grouped_products)  # Debugging output



        return {
            'doc_ids': docids,
            'doc_model': 'sale.order',
            'docs': docs,
            'section_lines': dict(section_lines),
            'part_descriptions': part_descriptions,
            'part_subtotals': part_subtotals,  # Pass to QWeb
            'grouped_products': grouped_products,
        }