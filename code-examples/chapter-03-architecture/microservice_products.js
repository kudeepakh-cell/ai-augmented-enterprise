// Chapter 3 — Microservice product service (Node.js / Express)
// Demonstrates independent service with its own data store and HTTP calls to peers

const express = require('express');
const app = express();

app.use(express.json());

// ─── GET /api/products/:id ────────────────────────────────────────────────────
app.get('/api/products/:id', async (req, res) => {
    try {
        // Own database — no shared schema
        const product = await db.products.findById(req.params.id);
        if (!product) return res.status(404).json({ error: 'Product not found' });

        const enriched = await enrichProductData(product);
        res.json(enriched);
    } catch (err) {
        console.error(err);
        res.status(500).json({ error: 'Internal server error' });
    }
});

// ─── GET /api/products ────────────────────────────────────────────────────────
app.get('/api/products', async (req, res) => {
    const { category, page = 1, limit = 20 } = req.query;
    const filter = category ? { category } : {};
    const products = await db.products.findAll(filter, { page, limit });
    res.json(products);
});

// ─── Enrich with inventory & pricing from peer services ──────────────────────
async function enrichProductData(product) {
    const [inventory, pricing] = await Promise.all([
        fetch(`http://inventory-service/api/stock/${product.id}`).then(r => r.json()),
        fetch(`http://pricing-service/api/price/${product.id}`).then(r => r.json()),
    ]);

    return {
        ...product,
        in_stock: inventory.quantity > 0,
        stock_count: inventory.quantity,
        current_price: pricing.price,
        original_price: pricing.list_price,
    };
}

// ─── Start ────────────────────────────────────────────────────────────────────
const PORT = process.env.PORT || 3001;
app.listen(PORT, () => console.log(`Products service listening on :${PORT}`));
