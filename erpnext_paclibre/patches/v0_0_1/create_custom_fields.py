import frappe
from erpnext_paclibre.setup.install import create_custom_fields_def

def execute():
    create_custom_fields_def()
