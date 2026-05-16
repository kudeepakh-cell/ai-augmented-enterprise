<?php
/**
 * Chapter 3 — Classic monolithic product controller (circa 2005 pattern).
 * Demonstrates tight coupling of data access, business logic, and rendering.
 */

class ProductController {
    private $db;

    public function __construct($db) {
        $this->db = $db;
    }

    public function showProduct($id) {
        // Data access inline
        $product = $this->db->query(
            "SELECT * FROM products WHERE id = ?", [$id]
        );

        // Business logic inline
        $discounted_price = $this->calculateDiscount($product);
        $product['display_price'] = $discounted_price;

        // Render HTML inline
        include 'templates/product.php';
    }

    public function calculateDiscount($product) {
        // Business rules embedded in controller
        if ($product['category'] == 'electronics' &&
            $product['price'] > 1000) {
            return $product['price'] * 0.9; // 10% off high-value electronics
        }
        return $product['price'];
    }

    public function listProducts($category = null) {
        if ($category) {
            $products = $this->db->query(
                "SELECT * FROM products WHERE category = ? ORDER BY name",
                [$category]
            );
        } else {
            $products = $this->db->query(
                "SELECT * FROM products ORDER BY name"
            );
        }
        include 'templates/product_list.php';
    }
}
?>
