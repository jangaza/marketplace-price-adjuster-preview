import importlib

import pytest
from pydantic import BaseModel

import kg.exceptions as exceptions
from kg.config import settings


@pytest.fixture(scope="session")
def mock_TokenManager():
    from kg.auth import TokenManager
    class MockTokenManager:
        token_manager = TokenManager()
        HEADERS1 = token_manager.HEADERS1
        HEADERS2 = token_manager.HEADERS2
    return MockTokenManager




@pytest.fixture(scope="function")
def mock_fetch_with_validation_factory(product_response, priceandcommission_response, updateprice_response): #? fixture factory pattern - this is very cool
    def create_mock(product_response_override=None, priceandcommission_response_override=None, updateprice_response_override=None):
        async def _mock_fetch(client=None, url=None, model: BaseModel=None, *args, **kwargs): #? this needs to be here for fixtures to work
            # if model:return json.loads(read_write_file(f'kg/schemas/{model.__name__}.json'))
            if model.__name__ == "ProductResponse":
                if product_response_override:
                    return product_response_override #? I could also use .parametrize with results.0.offers.1.price and custom func that edits the JSON, for bigger projects it would be good
                return product_response
            elif model.__name__ == "PriceAndCommissionResponse":
                if priceandcommission_response_override:
                    return priceandcommission_response_override 
                return priceandcommission_response
            elif model.__name__ == "UpdatePriceResponse":
                if updateprice_response_override:
                    return updateprice_response_override 
                return updateprice_response
        return _mock_fetch
    return create_mock


class TestManageGame:
    # async def setup() - for now its bit cumbersome

    @pytest.mark.asyncio
    async def test_good(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response):

        custom_mock = mock_fetch_with_validation_factory()
        monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
        import kg.main as main #? after monkeypatch!
        importlib.reload(main) #? notes down

        assert await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager)._manage_game(game_response, mock_client)


    @pytest.mark.parametrize("game_response,expected", [
        ({'id': '123', 'name': 'Test Game', 'productId': 'test-slug',
        'buyableStock': 0, 'popularityPosition': 1, 'priceChangeCounter': 5}, exceptions.NoStockError),

        ({'id': '123', 'name': 'Test Game', 'productId': 'test-slug',
        'buyableStock': 1, 'popularityPosition': 0, 'priceChangeCounter': 5}, exceptions.AlreadyBestOfferError),

        ({'id': '123', 'name': 'Test Game', 'productId': 'test-slug',
        'buyableStock': 1, 'popularityPosition': 1, 'priceChangeCounter': 2}, exceptions.NoPriceChangesError),
    ])
    @pytest.mark.asyncio
    async def test_basic_game_exceptions(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response, expected):

        custom_mock = mock_fetch_with_validation_factory()
        monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
        import kg.main as main #? after monkeypatch!
        importlib.reload(main) #? notes down

        with pytest.raises(expected):
            await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager)._manage_game(game_response, mock_client)


    @pytest.mark.asyncio
    async def test_merchant_is_present(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response, product_response):
        product_response['results'][0]['offers'][1]['merchantName'] = ''

        custom_mock = mock_fetch_with_validation_factory(product_response_override=product_response)
        monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
        import kg.main as main #? after monkeypatch!
        importlib.reload(main) #? notes down

        with pytest.raises(exceptions.MerchantNotInOffersError):
            await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager)._manage_game(game_response, mock_client)


    @pytest.mark.asyncio
    async def test_if_cheapestOfferId_matches_any_offer(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response, product_response):
        product_response['results'][0]['cheapestOfferId'][0] = ''

        custom_mock = mock_fetch_with_validation_factory(product_response_override=product_response)
        monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
        import kg.main as main #? after monkeypatch!
        importlib.reload(main) #? notes down

        with pytest.raises(exceptions.CheapestOfferIdError):
            await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager)._manage_game(game_response, mock_client)


    @pytest.mark.asyncio
    async def test_if_cheapest_offer_matches_cheapest_offer_1(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response, product_response):
        product_response['results'][0]['cheapestOfferId'][0] = '630e1e4d50184900019b9e3c'

        custom_mock = mock_fetch_with_validation_factory(product_response_override=product_response)
        monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
        import kg.main as main #? after monkeypatch!
        importlib.reload(main) #? notes down

        with pytest.raises(exceptions.CheapestOfferIdError):
            await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager)._manage_game(game_response, mock_client)


    @pytest.mark.asyncio
    async def test_if_cheapest_offer_matches_cheapest_offer_2(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response, product_response):
        product_response['results'][0]['offers'][1]['price'] = 6.03

        custom_mock = mock_fetch_with_validation_factory(product_response_override=product_response)
        monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
        import kg.main as main #? after monkeypatch!
        importlib.reload(main) #? notes down

        with pytest.raises(exceptions.CheapestOfferIdError):
            await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager)._manage_game(game_response, mock_client)


    @pytest.mark.asyncio
    async def test_minimum_price_to_drop(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response, product_response):
        product_response['results'][0]['offers'][0]['price'] = 0.25

        custom_mock = mock_fetch_with_validation_factory(product_response_override=product_response)
        monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
        import kg.main as main #? after monkeypatch!
        importlib.reload(main) #? notes down

        with pytest.raises(exceptions.MinPriceLimitError):
            await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager)._manage_game(game_response, mock_client)


    @pytest.mark.parametrize("merchantName", settings.DO_NOT_DROP_MERCHANTS) #? one test for each merchant
    @pytest.mark.asyncio
    async def test_dont_drop_merchants(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response, product_response, merchantName):
        product_response['results'][0]['offers'][0]['merchantName'] = merchantName

        custom_mock = mock_fetch_with_validation_factory(product_response_override=product_response)
        monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
        import kg.main as main #? after monkeypatch!
        importlib.reload(main) #? notes down

        with pytest.raises(exceptions.DoNotDropMerchantError):
            await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager)._manage_game(game_response, mock_client)

    # PriceDropError settings.MY_ACC_NAME - unnecessary test

    @pytest.mark.asyncio
    async def test_min_price_to_high(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response):

        custom_mock = mock_fetch_with_validation_factory()
        monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
        import kg.main as main #? after monkeypatch!
        importlib.reload(main) #? notes down

        with pytest.raises(exceptions.MinPriceTooHighError):
            await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager, min_prices_db={'node_id': 605})._manage_game(game_response, mock_client)


    @pytest.mark.asyncio
    async def test_max_drop(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response, product_response):
        lowest_price = product_response['results'][0]['offers'][0]['price']
        max_drop_int = settings.MAX_DROP / 100 #? should be fine
        product_response['results'][0]['offers'][1]['price'] = lowest_price+max_drop_int+1

        custom_mock = mock_fetch_with_validation_factory(product_response_override=product_response)
        monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
        import kg.main as main #? after monkeypatch!
        importlib.reload(main) #? notes down

        with pytest.raises(exceptions.PriceDropTooLargeError):
            await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager)._manage_game(game_response, mock_client)


    @pytest.mark.asyncio
    async def test_incorrect_price_drop_1(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response, updateprice_response):
        updateprice_response['price']['amount'] = -1

        custom_mock = mock_fetch_with_validation_factory(updateprice_response_override=updateprice_response)
        monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
        import kg.main as main #? after monkeypatch!
        importlib.reload(main) #? notes down

        with pytest.raises(exceptions.PriceIncorrectDrop):
            await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager)._manage_game(game_response, mock_client)

    @pytest.mark.asyncio
    async def test_incorrect_price_drop_2(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response, updateprice_response):
        updateprice_response['priceIWTR']['amount'] = -1

        custom_mock = mock_fetch_with_validation_factory(updateprice_response_override=updateprice_response)
        monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
        import kg.main as main #? after monkeypatch!
        importlib.reload(main) #? notes down

        with pytest.raises(exceptions.PriceIncorrectDrop):
            await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager)._manage_game(game_response, mock_client)











    #? cannot test due product_response being False
    # @pytest.mark.asyncio
    # async def test_ProductResponse(self, mock_client, monkeypatch, mock_fetch_with_validation_factory, mock_logger, mock_db, mock_TokenManager, game_response, product_response):
    #     product_response = False

    #     custom_mock = mock_fetch_with_validation_factory(product_response_override=product_response)
    #     monkeypatch.setattr('kg.utils.fetch_with_validation', custom_mock)
    #     import kg.main as main #? after monkeypatch!
    #     importlib.reload(main) #? notes down

    #     with pytest.raises(exceptions.ResponseError):
    #         await main.KinguinPriceManager(mock_logger, mock_db, mock_TokenManager).manage_game(game_response, mock_client)



    


