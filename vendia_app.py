"""
VENDIA — Prototype MVP (Phase 1)
Boutique en ligne multi-catégories.
Marque : NEXIA CONSULT

Ce prototype couvre :
- Un catalogue de produits par catégories
- Un panier d'achat
- Un tunnel de commande en PAIEMENT À LA LIVRAISON uniquement (adapté aux produits physiques)
- Un suivi de statut de commande (Nouvelle → Confirmée → En préparation → Expédiée → Livrée)
- Un espace admin (ajout produit, gestion des commandes, statistiques)

Note : Mobile Money / Carte bancaire seront ajoutés dans une phase ultérieure,
une fois le circuit de livraison validé.
"""

import streamlit as st
from datetime import datetime
import json

st.set_page_config(page_title="Vendia — Boutique en ligne", layout="wide", page_icon="🛍️")

# ---------- DONNÉES DE DÉMONSTRATION ----------
if "products" not in st.session_state:
    st.session_state.products = [
        {"id": 1, "name": "Écouteurs Bluetooth", "category": "Électronique", "price": 8500, "stock": 25},
        {"id": 2, "name": "Montre connectée", "category": "Électronique", "price": 22000, "stock": 12},
        {"id": 3, "name": "Sac à main femme", "category": "Mode", "price": 15000, "stock": 18},
        {"id": 4, "name": "Baskets homme", "category": "Mode", "price": 19500, "stock": 20},
        {"id": 5, "name": "Mixeur électrique", "category": "Maison", "price": 13000, "stock": 10},
        {"id": 6, "name": "Lot de casseroles", "category": "Maison", "price": 17500, "stock": 8},
    ]

if "cart" not in st.session_state:
    st.session_state.cart = {}  # {product_id: quantity}

if "orders" not in st.session_state:
    st.session_state.orders = []

if "page" not in st.session_state:
    st.session_state.page = "Boutique"

# ---------- LOGIQUE DE LIVRAISON (inspirée de Yango Delivery / Licy Express) ----------
# Tarif basé sur la zone de livraison (proxy de distance depuis Cocody, base de départ),
# plutôt qu'un forfait unique — comme observé chez Yango Delivery.
ZONE_FEES = {
    "Cocody (même commune)": 1000,
    "Plateau": 1500,
    "Marcory": 1500,
    "Treichville": 1600,
    "Yopougon": 2000,
    "Abobo": 2000,
    "Autre commune d'Abidjan": 1800,
}
DELIVERY_ZONES = list(ZONE_FEES.keys())

# Classe de colis selon le poids/volume — comme Yango (Moto ≤10kg / Auto ≤20kg)
PACKAGE_CLASSES = {
    "Léger — Moto (jusqu'à 10 kg)": 0,
    "Volumineux — Auto (jusqu'à 20 kg)": 1000,
}

# Créneaux de collecte/livraison par tournée — comme Licy Express
DELIVERY_SLOTS = [
    "Tour du matin (commande avant 11h → livraison 09h30-17h00)",
    "Tour de l'après-midi (commande avant 19h → livraison le lendemain matin)",
]

ORDER_STATUSES = ["Nouvelle", "Confirmée", "En préparation", "Expédiée", "Livrée", "Annulée"]


def add_to_cart(product_id):
    st.session_state.cart[product_id] = st.session_state.cart.get(product_id, 0) + 1


def remove_from_cart(product_id):
    if product_id in st.session_state.cart:
        del st.session_state.cart[product_id]


def get_product(product_id):
    return next((p for p in st.session_state.products if p["id"] == product_id), None)


def cart_total():
    total = 0
    for pid, qty in st.session_state.cart.items():
        prod = get_product(pid)
        if prod:
            total += prod["price"] * qty
    return total


# ---------- NAVIGATION ----------
st.markdown("## 🛍️ VENDIA")
st.caption("Boutique en ligne multi-catégories — Prototype Phase 1 · NEXIA CONSULT")

tabs = st.tabs(["🏬 Boutique", "🛒 Panier", "⚙️ Espace Admin"])

# ---------- ONGLET BOUTIQUE ----------
with tabs[0]:
    categories = sorted(set(p["category"] for p in st.session_state.products))
    selected_cat = st.selectbox("Filtrer par catégorie", ["Toutes"] + categories)

    filtered = st.session_state.products
    if selected_cat != "Toutes":
        filtered = [p for p in filtered if p["category"] == selected_cat]

    cols = st.columns(3)
    for idx, prod in enumerate(filtered):
        with cols[idx % 3]:
            with st.container(border=True):
                st.markdown(f"**{prod['name']}**")
                st.caption(prod["category"])
                st.markdown(f"### {prod['price']:,} FCFA".replace(",", " "))
                st.caption(f"Stock disponible : {prod['stock']}")
                if st.button("Ajouter au panier", key=f"add_{prod['id']}"):
                    add_to_cart(prod["id"])
                    st.success(f"{prod['name']} ajouté au panier ✅")

# ---------- ONGLET PANIER ----------
with tabs[1]:
    st.subheader("Votre panier")

    if not st.session_state.cart:
        st.info("Ton panier est vide. Ajoute des produits depuis la Boutique.")
    else:
        for pid, qty in list(st.session_state.cart.items()):
            prod = get_product(pid)
            if not prod:
                continue
            c1, c2, c3, c4 = st.columns([3, 1, 2, 1])
            c1.write(prod["name"])
            new_qty = c2.number_input("Qté", min_value=1, max_value=prod["stock"], value=qty, key=f"qty_{pid}", label_visibility="collapsed")
            st.session_state.cart[pid] = new_qty
            c3.write(f"{prod['price'] * new_qty:,} FCFA".replace(",", " "))
            if c4.button("🗑️", key=f"del_{pid}"):
                remove_from_cart(pid)
                st.rerun()

        st.markdown("---")
        st.markdown(f"### Total : {cart_total():,} FCFA".replace(",", " "))

        st.markdown("#### Informations de livraison")
        client_name = st.text_input("Nom complet")
        client_phone = st.text_input("Numéro de téléphone")
        client_zone = st.selectbox("Commune de livraison", DELIVERY_ZONES)
        client_address = st.text_area("Adresse précise (quartier, repère)")

        st.markdown("#### Détails de la livraison")
        c1, c2 = st.columns(2)
        with c1:
            package_class = st.radio("Type de colis", list(PACKAGE_CLASSES.keys()))
        with c2:
            delivery_slot = st.radio("Créneau de livraison", DELIVERY_SLOTS)

        zone_fee = ZONE_FEES[client_zone]
        class_surcharge = PACKAGE_CLASSES[package_class]
        delivery_fee = zone_fee + class_surcharge

        st.markdown("#### Paiement")
        st.info(f"💵 Paiement à la livraison uniquement pour le moment. "
                f"Frais de livraison ({client_zone}, {package_class.split(' — ')[0]}) : "
                f"{delivery_fee:,} FCFA".replace(",", " "))

        order_total = cart_total() + delivery_fee
        st.markdown(f"### Total à payer à la livraison : {order_total:,} FCFA".replace(",", " "))

        if st.button("✅ Confirmer la commande", type="primary"):
            if not client_name or not client_phone or not client_address:
                st.error("Merci de remplir toutes les informations de livraison.")
            else:
                order = {
                    "id": len(st.session_state.orders) + 1,
                    "client": client_name,
                    "phone": client_phone,
                    "zone": client_zone,
                    "address": client_address,
                    "package_class": package_class,
                    "delivery_slot": delivery_slot,
                    "payment_method": "Paiement à la livraison",
                    "items": [
                        {"name": get_product(pid)["name"], "qty": qty, "price": get_product(pid)["price"]}
                        for pid, qty in st.session_state.cart.items()
                    ],
                    "delivery_fee": delivery_fee,
                    "total": order_total,
                    "status": "Nouvelle",
                    "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
                }
                # Déduire le stock (simulation)
                for pid, qty in st.session_state.cart.items():
                    prod = get_product(pid)
                    if prod:
                        prod["stock"] = max(0, prod["stock"] - qty)

                st.session_state.orders.append(order)
                st.session_state.cart = {}
                st.success("🎉 Commande enregistrée ! Le client paiera en espèces à la réception du colis.")
                st.rerun()

# ---------- ONGLET ADMIN ----------
with tabs[2]:
    st.subheader("Espace Admin — Gestion de la boutique")

    admin_tabs = st.tabs(["📦 Produits", "🧾 Commandes", "📊 Statistiques"])

    with admin_tabs[0]:
        st.markdown("#### Ajouter un nouveau produit")
        with st.form("add_product_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                new_name = st.text_input("Nom du produit")
                new_cat = st.text_input("Catégorie")
            with c2:
                new_price = st.number_input("Prix (FCFA)", min_value=0, step=500)
                new_stock = st.number_input("Stock initial", min_value=0, step=1)
            if st.form_submit_button("Ajouter le produit"):
                if new_name and new_cat:
                    new_id = max([p["id"] for p in st.session_state.products], default=0) + 1
                    st.session_state.products.append({
                        "id": new_id, "name": new_name, "category": new_cat,
                        "price": new_price, "stock": new_stock,
                    })
                    st.success(f"Produit '{new_name}' ajouté.")
                else:
                    st.error("Merci de renseigner au moins le nom et la catégorie.")

        st.markdown("#### Catalogue actuel")
        for prod in st.session_state.products:
            st.write(f"- **{prod['name']}** ({prod['category']}) — {prod['price']:,} FCFA — Stock : {prod['stock']}".replace(",", " "))

    with admin_tabs[1]:
        st.markdown("#### Commandes reçues")
        if not st.session_state.orders:
            st.info("Aucune commande pour le moment.")
        else:
            for order in reversed(st.session_state.orders):
                with st.container(border=True):
                    status_color = {
                        "Nouvelle": "🔵", "Confirmée": "🟡", "En préparation": "🟠",
                        "Expédiée": "🟣", "Livrée": "🟢", "Annulée": "🔴",
                    }.get(order["status"], "⚪")
                    st.write(f"**Commande #{order['id']}** — {order['date']} — {status_color} {order['status']}")
                    st.write(f"Client : {order['client']} · {order['phone']}")
                    st.write(f"Livraison : {order.get('zone', '')} — {order['address']}")
                    st.write(f"Colis : {order.get('package_class', '—')}")
                    st.write(f"Créneau : {order.get('delivery_slot', '—')}")
                    st.write("Paiement : à la livraison (espèces)")
                    for item in order["items"]:
                        st.caption(f"  {item['qty']} × {item['name']} — {item['price'] * item['qty']:,} FCFA".replace(",", " "))
                    st.write(f"Frais de livraison : {order.get('delivery_fee', 0):,} FCFA".replace(",", " "))
                    st.write(f"**Total à encaisser : {order['total']:,} FCFA**".replace(",", " "))

                    new_status = st.selectbox(
                        "Mettre à jour le statut",
                        ORDER_STATUSES,
                        index=ORDER_STATUSES.index(order["status"]),
                        key=f"status_{order['id']}",
                    )
                    if new_status != order["status"]:
                        order["status"] = new_status
                        st.rerun()

    with admin_tabs[2]:
        st.markdown("#### Statistiques rapides")
        total_revenue = sum(o["total"] for o in st.session_state.orders)
        col1, col2, col3 = st.columns(3)
        col1.metric("Commandes reçues", len(st.session_state.orders))
        col2.metric("Chiffre d'affaires simulé", f"{total_revenue:,} FCFA".replace(",", " "))
        col3.metric("Produits au catalogue", len(st.session_state.products))

st.markdown("---")
st.caption("Vendia · Prototype Phase 1 (paiement à la livraison) · © NEXIA CONSULT")
