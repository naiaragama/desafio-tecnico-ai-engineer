import sys
import pandas as pd

# Functions to read datasets
df_customers = pd.read_csv("data\categories.csv")
df_categories = pd.read_csv("data\customers.csv")
df_orders_items = pd.read_csv("data\order_items.csv")
df_orders = pd.read_csv("data\orders.csv")
df_products = pd.read_csv("data/products.csv")
df_promotions = pd.read_csv("data\promotions.csv")

def get_customer_order_status(order_id: str) -> str:
    """Retrieve order status along with customer info using order_id."""
    order = df_orders[df_orders["id_pedido"] == order_id]
    if order.empty:
        return f"Order {order_id} not found."
        
    # Cross with client table to catch full name
    customer = df_customers[df_customers["id_cliente"] == order.iloc[0]["id_cliente"]]
    
    status = order.iloc[0]["status"]
    customer_name = customer.iloc[0]["nome"] if not customer.empty else "Unknown"
    
    return f"Order {order_id} for customer {customer_name} is currently: {status}"