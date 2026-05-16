"""
Chapter 3 — Serverless (FaaS) handler pattern.
Runs on-demand, stateless, auto-scales — no server provisioned.
"""
import json
import os
from typing import Any


def lambda_handler(event: dict, context: Any) -> dict:
    """
    AWS Lambda entry point for product enrichment.

    Args:
        event:   API Gateway proxy event dict.
        context: Lambda context object.

    Returns:
        API Gateway response dict with statusCode and body.
    """
    product_id = event.get("pathParameters", {}).get("id")
    if not product_id:
        return _response(400, {"error": "Missing product ID"})

    # No persistent connections — open per invocation (use connection pooling in prod)
    product = _fetch_product(product_id)
    if not product:
        return _response(404, {"error": "Product not found"})

    return _response(200, product)


def _fetch_product(product_id: str) -> dict | None:
    """Fetch from DynamoDB or RDS Proxy."""
    import boto3  # Available in Lambda runtime

    dynamodb = boto3.resource("dynamodb")
    table = dynamodb.Table(os.environ["PRODUCTS_TABLE"])
    result = table.get_item(Key={"id": product_id})
    return result.get("Item")


def _response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }
