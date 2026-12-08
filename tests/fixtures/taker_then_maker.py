from datamodel import Order, TradingState


class Trader:
    """Buys 4 at the ask at t=0 (only 2 are visible), then rests a bid of 3 at 9999."""

    def run(self, state: TradingState):
        product = "EMERALDS"
        if state.timestamp == 0:
            orders = [Order(product, 10002, 4)]
        elif state.position.get(product, 0) < 10:
            orders = [Order(product, 9999, 3)]
        else:
            orders = []
        return {product: orders}, 0, ""
