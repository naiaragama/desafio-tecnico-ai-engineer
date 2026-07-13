# Camada de dados: carregamento, limpeza e pré-processamentojoins dos CSVs.

from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
_DATA_DIR = BASE_DIR / "data"

# Mapeamentos de tradução para exibição ao cliente

STATUS_PEDIDO = {
    "pending":   "Aguardando pagamento",
    "confirmed": "Confirmado",
    "shipped":   "Enviado",
    "delivered": "Entregue",
    "cancelled": "Cancelado",
}

PAGAMENTO = {
    "pix":       "Pix",
    "boleto":    "Boleto",
    "debit":     "Débito",
    "credit_3x": "Cartão de crédito (3x)",
    "credit_6x": "Cartão de crédito (6x)",
    "credit_12x":"Cartão de crédito (12x)",
}

STATUS_PRODUTO = {
    "active":       "Disponível",
    "discontinued": "Descontinuado",
    "coming_soon":  "Em breve",
}


# 1. Carga bruta dos CSVs

def _load_raw() -> dict[str, pd.DataFrame]:
    return {
        "customers":   pd.read_csv(_DATA_DIR / "customers.csv"),
        "categories":  pd.read_csv(_DATA_DIR / "categories.csv"),
        "order_items": pd.read_csv(_DATA_DIR / "order_items.csv"),
        "orders":      pd.read_csv(_DATA_DIR / "orders.csv"),
        "products":    pd.read_csv(_DATA_DIR / "products.csv"),
        "promotions":  pd.read_csv(_DATA_DIR / "promotions.csv"),
    }


# 2. Limpeza / tipagem

def _clean(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    # Products
    p = raw["products"].copy()
    p["price_brl"]       = pd.to_numeric(p["price_brl"], errors="coerce")
    p["stock_quantity"]  = pd.to_numeric(p["stock_quantity"], errors="coerce").fillna(0).astype(int)
    p["created_at"]      = pd.to_datetime(p["created_at"], errors="coerce")
    # Traduz status para exibição
    p["status_label"]    = p["status"].map(STATUS_PRODUTO).fillna(p["status"])
    # Descarta coluna specs (JSON bruto)
    raw["products"] = p

    # Orders
    o = raw["orders"].copy()
    o["order_date"]          = pd.to_datetime(o["order_date"], errors="coerce")
    o["estimated_delivery"]  = pd.to_datetime(o["estimated_delivery"], errors="coerce")
    o["total_brl"]           = pd.to_numeric(o["total_brl"], errors="coerce")
    # Nulos: preenche com string vazia 
    o["tracking_code"]       = o["tracking_code"].fillna("Ainda não disponível")
    o["notes"]               = o["notes"].fillna("")
    # Traduções para exibição
    o["status_label"]        = o["status"].map(STATUS_PEDIDO).fillna(o["status"])
    o["payment_label"]       = o["payment_method"].map(PAGAMENTO).fillna(o["payment_method"])
    raw["orders"] = o

    # Promotions
    pr = raw["promotions"].copy()
    pr["is_active"]       = pd.to_numeric(pr["is_active"], errors="coerce").fillna(0).astype(int)
    pr["discount_percent"]= pd.to_numeric(pr["discount_percent"], errors="coerce")
    raw["promotions"] = pr

    return raw


# 3. Joins e visões analíticas

def _build_views(clean: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    products    = clean["products"]
    categories  = clean["categories"]
    promotions  = clean["promotions"]
    orders      = clean["orders"]
    customers   = clean["customers"]
    order_items = clean["order_items"]

    # Produtos enriquecidos com nome da categoria
    products_with_category = products.merge(
        categories[["category_id", "name"]].rename(columns={"name": "category_name"}),
        on="category_id",
        how="left",
    )

    # Promoções ativas com dados do produto
    active_promotions = (
        promotions[promotions["is_active"] == 1]
        .merge(
            products[["product_id", "name", "price_brl"]],
            on="product_id",
            how="inner",
        )
        .rename(columns={"description": "promocao", "name": "produto"})
    )

    # Pedidos enriquecidos com nome do cliente
    orders_with_customer = orders.merge(
        customers[["customer_id", "name"]].rename(columns={"name": "customer_name"}),
        on="customer_id",
        how="left",
    )

    # Itens de pedido enriquecidos com dados do produto
    order_items_with_product = order_items.merge(
        products[["product_id", "name", "price_brl"]],
        on="product_id",
        how="inner",
    )

    return {
        "products_with_category":   products_with_category,
        "active_promotions":        active_promotions,
        "orders_with_customer":     orders_with_customer,
        "order_items_with_product": order_items_with_product,
    }


# 4. Inicialização

_raw        = _load_raw()
_clean_data = _clean(_raw)
_views      = _build_views(_clean_data)

# DataFrames base
df_products    = _clean_data["products"]
df_categories  = _clean_data["categories"]
df_orders      = _clean_data["orders"]
df_customers   = _clean_data["customers"]
df_order_items = _clean_data["order_items"]
df_promotions  = _clean_data["promotions"]

# Visões
view_products_with_category   = _views["products_with_category"]
view_active_promotions        = _views["active_promotions"]
view_orders_with_customer     = _views["orders_with_customer"]
view_order_items_with_product = _views["order_items_with_product"]
