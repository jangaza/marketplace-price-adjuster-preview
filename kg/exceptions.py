
# Result Objects (Dataclasses) is also a good way, but I choose this more pythonic way (plus this works great with pytest)

class GameError(Exception):
    """Base exception for game management errors."""
    pass


# Stock and Offer Status Errors
class BlockedOffer(GameError):
    """Raised when a offer is blocked for any reason."""
    pass


class SpaActive(GameError):
    """Raised when "Smart Pricing Assistant" it active on offer."""
    pass


class NoStockError(GameError):
    """Raised when a game has no available stock."""
    pass


class AlreadyBestOfferError(GameError):
    """Raised when a offer is already the best offer."""
    pass


class NoPriceChangesError(GameError):
    """Raised when there is not enough free price changes available."""
    pass


# API Response Errors
class ResponseError(GameError):
    """Raised when request to fetch_with_validation failed"""
    pass


class CheapestOfferIdError(GameError):
    """Raised when there's an issue with the cheapest offer ID."""
    # """Raised when cheapestOfferId does not correspond to the actual offer."""
    pass


class PriceCalculationError(GameError):
    """Raised when price and commission calculation fails."""
    pass


class PriceDropError(GameError):
    """Raised when the price drop operation fails."""
    pass


class PriceIncorrectDrop(GameError):
    """Raised when price did not drop to correct/desired price."""
    pass


# Merchant and Offer Errors
class MerchantNotInOffersError(GameError):
    """Raised when the merchant is not found in the offers list."""
    pass


class DoNotDropMerchantError(GameError):
    """Raised when the cheapest offer belongs to a merchant in the do-not-drop list."""
    pass


# Price Limit Errors
class MinPriceTooHighError(GameError):
    """Raised when the min_price(from KG_min_prices_db.json) is higher than the lowest price(price change to)."""
    pass


class PriceDropTooLargeError(GameError):
    """Raised when the price drop is larger than the absolute maximum allowed."""
    pass


class MinPriceLimitError(GameError):
    """Raised when attempting to drop below the absolute minimum possible price."""
    pass

# Other
class OtherError(GameError):
    """Something random, for debugging."""
    pass