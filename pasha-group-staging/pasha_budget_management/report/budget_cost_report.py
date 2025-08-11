from openpyxl.styles.builtins import total

from odoo import models, api


class BudgetReport(models.AbstractModel):
    _name = 'report.pasha_budget_management.budget_report_template'
    _description = 'Budget Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        budgets = self.env['budget.management'].browse(docids)
        return {
            'doc_ids': docids,
            'doc_model': 'budget.management',
            'docs': budgets,
            'report_data': self._report_common_data,
            'get_data': self._get_budget_data,
            'get_totals': self._get_report_totals,
        }

    def _get_budget_data(self, budget):
        """Prepare all data needed for a single budget"""
        budget.ensure_one()
        return {
            'manufacturing': self._get_manufacturing_data(budget),
            'other_products': self._get_other_product_data(budget),
            'other_costs': self._get_other_cost_data(budget),
        }

    def _report_common_data(self, budget):
        budget.ensure_one()
        so = budget.sale_order_id
        return {
            'title': so.quotation_title,
            'project': so.project_id.name,
            'customer': so.partner_id.name,
            'location': so.partner_id.address_get()
        }


    def _get_manufacturing_data(self, budget):
        """Get formatted data for manufacturing products"""
        products = []
        for line in budget.finish_product_line_ids:
            cost = line.quantity * line.unit_price
            margin = line.subtotal - cost
            margin_percent = (margin / line.subtotal * 100) if line.subtotal else 0
            products.append({
                'name': line.product_id.name,
                'sales_value': line.sale_price * line.quantity,
                'cost': cost,
                'margin': margin,
                'margin_percent': line.margin_percent,
            })
        return products

    def _get_other_product_data(self, budget):
        """Get formatted data for other products"""
        products = []
        for line in budget.other_product_line_ids:
            cost = line.quantity * line.unit_price
            margin = line.subtotal - cost
            margin_percent = (margin / line.subtotal * 100) if line.subtotal else 0
            products.append({
                'name': line.product_id.name,
                'sales_value': line.sale_price * line.quantity,
                'cost': cost,
                'margin': margin,
                'margin_percent': line.margin_percent,
            })
        return products

    def _get_other_cost_data(self, budget):
        """Get formatted data for other costs"""
        costs = []
        manufacturing = self._get_manufacturing_data(budget)
        other_products = self._get_other_product_data(budget)

        mfg_sales = sum(p['sales_value'] for p in manufacturing)
        other_prod_sales = sum(p['sales_value'] for p in other_products)

        total_sales = mfg_sales+other_prod_sales


        for line in budget.other_cost_line_ids:
            cost =  line.unit_price * line.quantity,
            margin =  line.subtotal - (line.unit_price * line.quantity)
            costs.append({
                'name': line.product_id.name,
                # 'sales_value':line.sale_price * line.quantity,
                'cost':  line.unit_price * line.quantity,
                # 'margin': margin,
                'margin_percent': (line.unit_price * line.quantity)/total_sales *100,
            })
        return costs

    def _get_report_totals(self, budget):
        """Calculate all report totals for a budget"""
        manufacturing = self._get_manufacturing_data(budget)
        other_products = self._get_other_product_data(budget)
        other_costs = self._get_other_cost_data(budget)

        mfg_sales = sum(p['sales_value'] for p in manufacturing)
        mfg_cost = sum(p['cost'] for p in manufacturing)
        mfg_margin = sum(p['margin'] for p in manufacturing)

        other_prod_sales = sum(p['sales_value'] for p in other_products)
        other_prod_cost = sum(p['cost'] for p in other_products)
        other_prod_margin = sum(p['margin'] for p in other_products)

        # other_cost_sales = sum(c['sales_value'] for c in other_costs)
        other_cost_cost = sum(c['cost'] for c in other_costs)
        # other_cost_margin = sum(c['margin'] for c in other_costs)

        total_sales = mfg_sales + other_prod_sales
        total_cost = mfg_cost + other_prod_cost
        total_margin = mfg_margin + other_prod_margin

        return {
            'manufacturing': {
                'sales': mfg_sales,
                'cost': mfg_cost,
                'margin': mfg_margin,
                'margin_percent': (mfg_margin / mfg_sales * 100) if mfg_sales else 0,
            },
            'other_products': {
                'sales': other_prod_sales,
                'cost': other_prod_cost,
                'margin': other_prod_margin,
                'margin_percent': (other_prod_margin / other_prod_sales * 100) if other_prod_sales else 0,
            },
            'other_costs': {
                # 'sales': other_cost_sales,
                'cost': other_cost_cost,
                # 'margin': other_cost_margin,
                # 'margin_percent': (other_cost_margin / other_cost_sales * 100) if other_cost_sales else 0,
            },
            'total_cost':{
                'cost': total_cost,
                'sales': other_prod_sales+mfg_sales,
                'margin': other_prod_margin + mfg_margin,
                'margin_percent': ((other_prod_margin+mfg_margin) / (other_prod_sales+mfg_sales) * 100)

            },
            'grand': {
                'sales': total_sales,
                'cost': total_cost+other_cost_cost,
                'margin': total_margin,
                'net_margin': total_margin-other_cost_cost,
                'margin_percent': ((total_margin-other_cost_cost)/total_sales  * 100),
            }
        }