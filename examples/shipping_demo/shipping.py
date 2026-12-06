def shipping_fee(subtotal, free_threshold=100):
    return 0 if subtotal > free_threshold else 8
