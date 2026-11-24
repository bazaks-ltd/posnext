# Copyright (c) 2026, Bazaks and contributors
# For license information, please see license.txt

import unittest
from unittest.mock import patch

import frappe

import pos_next.pos_next.report.sales_by_cost_center_base as report_base
from pos_next.pos_next.report.sales_by_cost_center_base import (
	CurrentShiftSalesByCostCenterReport,
	DailySalesByCostCenterReport,
)


class TestSalesByCostCenterReport(unittest.TestCase):
	def test_daily_report_uses_item_amount_for_cost_center_subtotal(self):
		report, captured_queries = self._make_report(DailySalesByCostCenterReport)

		report._build_columns()
		report._get_item_amount_by_cost_center()

		amount_column = next(column for column in report.columns if column["fieldname"] == "amount")
		self.assertEqual(amount_column["label"], "Amount")
		self.assertIn("SUM(sii.base_amount) AS amount", captured_queries[0])
		self.assertNotIn("SUM(sii.base_net_amount) AS amount", captured_queries[0])

	def test_current_shift_report_keeps_net_total_subtotal(self):
		report, captured_queries = self._make_report(
			CurrentShiftSalesByCostCenterReport,
			{"pos_opening_shift": "POS-OPENING-0001"},
		)

		with patch.object(report_base.frappe.db, "has_column", return_value=True):
			report._build_columns()
			report._get_item_amount_by_cost_center()

		net_column = next(column for column in report.columns if column["fieldname"] == "net_total")
		self.assertEqual(net_column["label"], "Net Total")
		self.assertIn("SUM(sii.base_net_amount) AS net_total", captured_queries[0])

	def _make_report(self, report_class, extra_filters=None):
		captured_queries = []

		class DummyDB:
			def get_default(self, key):
				return 2

			def sql(self, query, *args, **kwargs):
				captured_queries.append(query)
				return []

		filters = {
			"company": "Premium Care Clinic",
			"from_date": "2026-06-24",
			"to_date": "2026-06-24",
			"include_non_pos": 0,
		}
		filters.update(extra_filters or {})

		def get_cached_value(doctype, name, fieldname):
			if doctype == "Company":
				return "MUR"
			return 100

		with (
			patch.object(report_base, "_", lambda value, *args, **kwargs: value),
			patch.object(frappe, "get_cached_value", get_cached_value),
			patch.object(frappe, "db", DummyDB(), create=True),
		):
			report = report_class(filters)
			report._test_patches = (
				patch.object(report_base, "_", lambda value, *args, **kwargs: value),
				patch.object(frappe, "get_cached_value", get_cached_value),
				patch.object(frappe, "db", report_base.frappe.db, create=True),
			)

		return report, captured_queries
