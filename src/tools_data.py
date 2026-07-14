# Ferramentas do agente: apenas lógica de consulta e formatação.
# Toda carga e joins estão em data_layer.py.

import pandas as pd
from langchain_core.tools import tool

from src.data_layer import (
    df_products,
    df_categories,
    view_products_with_category,
    view_active_promotions,
    view_orders_with_customer,
    view_order_items_with_product,
)


@tool
def get_product_details(product_name: str) -> str:
    """Busca preço, estoque e categoria de um produto pelo nome ou descrição.
    Aceita nomes parciais (ex: 'violão Yamaha', 'Stratocaster', 'Les Paul').
    """
    # Busca direta: termo completo no nome ou descrição
    mask = (
        df_products["name"].str.contains(product_name, case=False, na=False) |
        df_products["description"].str.contains(product_name, case=False, na=False)
    )
    result = view_products_with_category[mask]

    # Busca por palavras-chave separadas caso não encontre (ex: "violão Yamaha" → "Yamaha")
    if result.empty:
        for termo in product_name.split():
            if len(termo) > 3:
                mask = (
                    df_products["name"].str.contains(termo, case=False, na=False) |
                    df_products["description"].str.contains(termo, case=False, na=False)
                )
                result = view_products_with_category[mask]
                if not result.empty:
                    break

    if result.empty:
        return f"Produto '{product_name}' não encontrado no catálogo."

    detalhes = (
        result[["name", "category_name", "price_brl", "stock_quantity", "status_label"]]
        .head(5)
        .to_string(index=False)
    )
    return f"Produtos encontrados para '{product_name}':\n{detalhes}"


@tool
def get_customer_order_status(order_id: str) -> str:
    """Retorna status, rastreio e previsão de entrega de um pedido pelo número."""
    try:
        order_id = int(order_id)
    except (ValueError, TypeError):
        return f"Número de pedido inválido: '{order_id}'. Por favor, informe apenas o número."

    order = view_orders_with_customer[
        view_orders_with_customer["order_id"] == order_id
    ]

    if order.empty:
        return f"Pedido {order_id} não encontrado."

    row = order.iloc[0]
    entrega = (
        row["estimated_delivery"].strftime("%d/%m/%Y")
        if pd.notna(row["estimated_delivery"])
        else "Data não disponível"
    )

    return (
        f"Pedido {order_id} — Cliente: {row['customer_name']}\n"
        f"Status: {row['status_label']}\n"
        f"Pagamento: {row['payment_label']}\n"
        f"Rastreio: {row['tracking_code']}\n"
        f"Previsão de entrega: {entrega}"
    )


@tool
def get_order_items(order_id: str) -> str:
    """Lista os produtos, quantidades e preços dentro de um pedido."""
    try:
        order_id = int(order_id)
    except (ValueError, TypeError):
        return f"Número de pedido inválido: '{order_id}'. Por favor, informe apenas o número."

    items = view_order_items_with_product[
        view_order_items_with_product["order_id"] == order_id
    ]

    if items.empty:
        return f"Nenhum item encontrado para o pedido {order_id}."

    detalhes = (
        items[["name", "quantity", "price_brl"]]
        .to_string(index=False)
    )
    return f"Itens do pedido {order_id}:\n{detalhes}"


@tool
def get_active_promotions() -> str:
    """Lista todas as promoções ativas com desconto e preço original."""
    if view_active_promotions.empty:
        return "No momento não temos promoções ativas."

    resultado = (
        view_active_promotions[["promocao", "produto", "discount_percent", "price_brl"]]
        .to_string(index=False)
    )
    return f"Promoções ativas:\n{resultado}"


@tool
def get_products_by_category(category_name: str) -> str:
    """Lista produtos em estoque por categoria (ex: 'Guitarras', 'Violões', 'Teclados')."""
    filtro = view_products_with_category[
        view_products_with_category["category_name"].str.contains(category_name, case=False, na=False)
    ]

    produtos_ativos = filtro[
        (filtro["stock_quantity"] > 0) &
        (filtro["status"] == "active")
    ]

    if produtos_ativos.empty:
        if filtro.empty:
            return f"Categoria '{category_name}' não encontrada."
        return f"Sem estoque no momento para a categoria '{category_name}'."

    resultado = (
        produtos_ativos[["name", "price_brl", "stock_quantity"]]
        .head(5)
        .to_string(index=False)
    )
    return f"Principais opções na categoria '{category_name}':\n{resultado}"
