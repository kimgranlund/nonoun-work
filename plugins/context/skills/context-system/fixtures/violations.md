---
cnl: requirement
---
# Checkout requirements

<!-- Fail case for lint_cnl.py with fixtures/rules.json and fixtures/vocabulary.json.
     Each numbered sentence trips exactly one rule, named in its trailing comment.
     fixtures/rules.json supplies the schema, unknown-concept and no-source findings. -->

1. The cart service MUST store each order. <!-- hidden-label -->
2. Orders are kept for audit. <!-- no-pattern -->
3. The billing engine MUST issue a receipt. <!-- unresolved-slot -->
4. The checkout service MUST retry the payment as appropriate. <!-- banned-word -->
5. The checkout MUST email a receipt. <!-- alt-label -->
6. For each refund, the checkout service MUST log the amount. <!-- deprecated-pattern -->
