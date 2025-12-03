"""
Pydantic models to verify responses contain this data (more is allowed).
schemas/*.json contains exact json data matching these models. 
"""


from typing import NamedTuple

from pydantic import BaseModel, ConfigDict, conlist


class GameFuncResults(NamedTuple):
    name: str
    game_link: str
    price_diff: str



#todo strict=True ?
#btw it doesnt validate if its str/int/bool - do more testing

#* make sure this 100% matches schemas/*.json
class ProductResponse(BaseModel):
    class Result(BaseModel):
        name: str
        qty: int
        textQty: int
        price: float
        cheapestOfferId: list[str]
        regionId: int #do I need this?
        kinguinId: int
        productId: str

        class Offer(BaseModel):
            name: str
            offerId: str
            price: float
            qty: int
            textQty: int
            availableQty: int
            availableTextQty: int
            merchantName: str
        offers: list[Offer]
        offersCount: int
        totalQty: int
        merchantName: list[str]
    # results: list[Result]
    results: conlist(Result, min_length=1, max_length=1) # successfully tested


    model_config = ConfigDict(extra='allow')



#* make sure this 100% matches schemas/*.json
class OffersResponse(BaseModel):
    class OfferList(BaseModel):
        class Offer(BaseModel):
            id: str
            productId: str
            name: str
            sellerId: int
            status: str
            block: str | None

            class PriceIWTR(BaseModel):
                amount: int
                currency: str
            priceIWTR: PriceIWTR

            class Price(BaseModel):
                amount: int
                currency: str
            price: Price
            unitPrice: float

            class CommissionRule(BaseModel):
                id: str
                ruleName: str
                fixedAmount: int
                percentValue: int
            commissionRule: CommissionRule
            buyableStock: int

            class PopularityBid(BaseModel):
                amount: int
                currency: str
            popularityBid: PopularityBid
            popularityPosition: int
            popularity: float
            buyButtonProbability: float
            buyButtonBidEnabled: bool
            hasBuyButtonDeal: bool
            salesBoosterActivationDate: str | None
            salesBoosterRenewal: bool
            priceChangeCounter: int
        offerList: list[Offer]
    _embedded: OfferList

    class Page(BaseModel):
        size: int
        totalElements: int
        totalPages: int
        number: int
    page: Page


    model_config = ConfigDict(extra='allow')



#* make sure this 100% matches schemas/*.json
class PriceAndCommissionResponse(BaseModel):
    rule: str
    priceIWTR: int
    price: int
    fixedAmount: int
    percentValue: int

    model_config = ConfigDict(extra='allow')



# the res is practically same as OffersResponse
#* make sure this 100% matches schemas/*.json
class UpdatePriceResponse(BaseModel):
    id: str
    productId: str
    name: str

    class PriceIWTR(BaseModel):
        amount: int
        currency: str
    priceIWTR: PriceIWTR

    class Price(BaseModel):
        amount: int
        currency: str
    price: Price
    unitPrice: float

    class CommissionRule(BaseModel):
        id: str
        ruleName: str
        fixedAmount: int
        percentValue: int
    commissionRule: CommissionRule
    popularityPosition: int
    popularity: float
    priceChangeCounter: int
    
    model_config = ConfigDict(extra='allow')



#* make sure this 100% matches schemas/*.json
class SalesBoosterResponse(BaseModel):
    id: str

    class PopularityBid(BaseModel):
        amount: int
        currency: str
    popularityBid: PopularityBid

    model_config = ConfigDict(extra='allow')
