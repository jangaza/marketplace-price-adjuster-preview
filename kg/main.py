import asyncio
import json
from datetime import datetime

import httpx

import kg.exceptions as exceptions
from kg import schemas
from kg.auth import TokenManager
from kg.config import settings
from kg.utils import fetch_with_validation, read_write_file, sync_wapper_pushsafer_notification

from .utils import sync_db_write


class KinguinPriceManager():
    def __init__(self, logger):
    # def __init__(self, logger, db_connection=None, token_manager=None, min_prices_db=None): # not sure why I have it like this
        # self.conn = (db_connection or sqlite3.connect(f'{settings.DATABASES_PATH}/DATABASE.db'))
        # self.token_manager = token_manager if token_manager is not None else TokenManager()'
        # self.min_prices_db = min_prices_db if min_prices_db else {}
        
        self.token_manager = TokenManager()
        self.logger = logger
        self.start_time = datetime.now().isoformat()
        self.priceQuotaSet = None
        self.sleepDuratinMin = 10
        # self.semaphore = Semaphore(10)


    # if I have more functions that are sync... rn only two needs this
    # async def run_sync_func(self, blocking_func, *args):
    #     """Runs a blocking function in a separate thread and returns the result."""
    #     loop = asyncio.get_running_loop()
    #     return await loop.run_in_executor(None, blocking_func, args)


    # @main_exception_handler
    async def main(self) -> None:
        self.logger.debug(f'{self.start_time=}')

        sleepDuratinMin = 10
        self.logger.debug(f'{sleepDuratinMin=}')

        self.dropped_games: schemas.GameFuncResults = []
        page = settings.START_PAGE


        if settings.ENVIRONMENT == 'dev':
            # for testing to have always fresh KG_min_prices_db.json

            self.logger.info('downloading KG_min_prices.db')

            from .utils import sync_dl_min_prices_db
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, sync_dl_min_prices_db)



        # limits = httpx.Limits(max_connections=100, max_keepalive_connections=100) # experiment with this?
        # limits = httpx.Limits()
        transport = httpx.AsyncHTTPTransport(retries=5)
        async with httpx.AsyncClient(transport=transport, timeout=50) as client:

            while True:
                self.logger.info(f'{page=}')
                # headers1 = await self.safe_token_manager(self.token_manager.HEADERS1)
                res = await fetch_with_validation(client, f'https://gateway.kinguin.net/sales-manager-api/api/v1/offers?page={page}&size={settings.SIZE_PER_TASK}&status=ACTIVE', token_manager_with_headers=self.token_manager.HEADERS1, model=schemas.OffersResponse)
                if not res:
                    self.logger.warning(f'getting all games error - fetch_with_validation {res=}')
                    break
                
                if not res['_embedded']['offerList']:
                    break
                page+=1

                # self.min_prices_db = read_write_file(settings.DATABASES_PATH+'KG_min_prices_db.json', 'r', file_type='json')
                loop = asyncio.get_running_loop()
                self.min_prices_db = await loop.run_in_executor(None, read_write_file, settings.DATABASES_PATH+'KG_min_prices_db.json', 'r', None, 'json')
                if not self.min_prices_db:
                    raise ValueError('self.min_prices_db is None')
                


                #? check notes for detailed explanation of how AsyncClient+TaskGroup works
                # tasks = dict()
                tasks = set() #? strong reference
                try: #? error handling for TaskGroup() is weird - asyncio.gather() has return_exceptions which is easy
                    async with asyncio.TaskGroup() as tg:
                        # self.logger.info(res['_embedded']['offerList'])
                        for game in res['_embedded']['offerList']:
                            tasks.add(tg.create_task(self._manage_game_wrapper(game, client), name=game['productId']))
                            # tasks[task] = game['productId']

                # except* exceptions.GameError as exc_group: # this is moved to _manage_game_wrapper (here it doesnt make sence)
                #     self.logger.debug(exc_group.exceptions) #? doesnt contain any data about the task
                except* BaseException as exc_group: # this is quite bad if happens, it means something big as CancelledError happened (which is not catched be normal Exception)
                    self.logger.critical(exc_group.exceptions, exc_info=True)
                    await sync_wapper_pushsafer_notification('KG dropping Error', 'syncio.TaskGroup() - BaseException', 0, 5)

                #! what im doing here is bit retarted
                # this loop: is just getting the same exceptions for second time
                # not sure if TaskGroup was the right call because of the exceptions hmm, TaskGroup cancells all tasks if any raises exception, and im trying to prevent that, seems weird
                # checkout _manage_game_wrapper
                # for task in tasks:
                #     # break
                #     # it took me whole afternoon to figure out that you need to use repr(tash.exception())
                #     # also when you print(tasks) it has all the data I needed
                #     try:
                #         task_result = task.result()
                #         # task didnt raise exception(so it droped price i guess):
                #         dropped_games.append('task_result')
                #     except Exception as e: #? this doesnt exceptions from BaseException btw
                #         self.logger.debug(f"{repr(e)} - https://www.kinguin.net/category/kpcId/{task.get_name()}")



                self.logger.debug('done, waiting')
                await asyncio.sleep(2)
        self.logger.info(f'end {page=}')
        page = 0

        self.logger.info('dropped_games:')
        for game in self.dropped_games:
            self.logger.info(f'{game.price_diff} {game.game_link}')

        # another double-check
        if len(self.dropped_games) != len(set(self.dropped_games)):
            self.logger.error('len(dropped_games) != len(set(dropped_games))')

        # input('all good?')


    async def _manage_game_wrapper(self, game, client):
        try:
            result = await self._manage_game(game, client)
            self.dropped_games.append(result)
            self.logger.debug(f'{result}')
            await asyncio.sleep(2)

        except exceptions.GameError as e: # interesting way how to log outcome of a task/func
            self.logger.debug(repr(e))

        except Exception as e:
            self.logger.error(
                f"Task for product {game['name']} failed with {type(e).__name__}: {e} - "
                f"https://www.kinguin.net/category/kpcId/{game['productId']}",
                exc_info=True
            )
            # raise - if you re-raise the exception, other tasks will be CancelledError/killed
    

    async def _manage_game(self, game: dict, client: httpx.Client) -> bool | str:
        # self.logger.info(f'{game['name']}')

        node_id = game['id']
        product_name = game['name']
        product_id = game['productId']
        # slug = game['productId']
        game_link = f"https://www.kinguin.net/category/kpcId/{game['productId']}"


        if game['block']: # ignore all games with some kind of block (e.g. 'ADMIN_INDIE_VALLEY')
            raise exceptions.BlockedOffer(game['block'])
        
        if game['buyableStock'] <= 0:
            raise exceptions.NoStockError

        #* booster
        if game['salesBoosterActivationDate']:
            # if buyButtonProbability is more then 0% - funnily it can be changed only in API (product price too high for booster)
            # AND buyButtonProbability is less then MIN_BUYBUTTONPROBABILITY% 
            # AND bid is less then X cents 
            # -> up the bid by one cent

            # LOWERING:
            # if buyButtonProbability is 100% 
            # AND booster_popularitybid > 1cent - dont make it 0cents, dunno what happens(it may disable it completely)
            # -> lower bid by one cent
            booster_buybuttonprobability = int(game['buyButtonProbability']) # convert to int
            booster_popularitybid = int(game['popularityBid']['amount'])
            if booster_buybuttonprobability > 0 and booster_buybuttonprobability < settings.MIN_BUYBUTTONPROBABILITY and booster_popularitybid < settings.MAX_BID:
                if settings.DROPPING:
                    payload = json.dumps({"maxBid": booster_popularitybid+1})
                    res = await fetch_with_validation(client, f'https://gateway.kinguin.net/sales-manager-api/api/v1/offers/{node_id}/popularity', token_manager_with_headers=self.token_manager.HEADERS1, model=schemas.SalesBoosterResponse, data=payload, method='post')
                    if not res:
                        self.logger.warning(f'salesBooster UP error - fetch_with_validation {res=}')

                booster_price_diff = f'{booster_buybuttonprobability}<{settings.MIN_BUYBUTTONPROBABILITY}|{booster_popularitybid}<{settings.MAX_BID}'
                self.logger.info(f'salesBooster UP: {booster_price_diff} - {game_link} - {product_name} - {node_id}')
                return schemas.GameFuncResults(
                    product_name,
                    game_link,
                    booster_price_diff
                )
            elif booster_buybuttonprobability == 100 and booster_popularitybid > 1:
                if settings.DROPPING:
                    payload = json.dumps({"maxBid": booster_popularitybid-1})
                    res = await fetch_with_validation(client, f'https://gateway.kinguin.net/sales-manager-api/api/v1/offers/{node_id}/popularity', token_manager_with_headers=self.token_manager.HEADERS1, model=schemas.SalesBoosterResponse, data=payload, method='post')
                    if not res:
                        self.logger.warning(f'salesBooster DOWN error - fetch_with_validation {res=}')

                booster_price_diff = f'{booster_buybuttonprobability}=100|{booster_popularitybid}>1'
                self.logger.info(f'salesBooster DOWN: {booster_price_diff} - {game_link} - {product_name} - {node_id}')
                return schemas.GameFuncResults(
                    product_name,
                    game_link,
                    booster_price_diff
                )

            else:
                self.logger.debug('salesBooster unchanged')

        if game['spaActive']: # "Smart Pricing Assistant", L is testing it for now
            raise exceptions.SpaActive

        if game['popularityPosition'] == 0: # this I think can include booster bid
            raise exceptions.AlreadyBestOfferError

        if game['priceChangeCounter'] >= 3: # it goes up each paid drop (btw its all billed once a day)
            raise exceptions.NoPriceChangesError


        # headers1 = await self.safe_token_manager(self.token_manager.HEADERS1)
        res = await fetch_with_validation(client, f'https://gateway.kinguin.net/esa/api/v1/products?productId={product_id}', token_manager_with_headers=self.token_manager.HEADERS2, model=schemas.ProductResponse)

        # with open('ProductResponse.json', 'w') as file:
        #     json.dump(res, file, indent=4)

        if not res:
            self.logger.debug(f'fetch_with_validation None - {product_id}')
            raise exceptions.ResponseError('ProductResponse')
        res = res['results'][0]


        #* sort res['offers'] by prices
        res['offers'].sort(key = lambda x: x['price'])

        #* it will not work bcs I sort offers my self, which may not match actually lowest offer in the offer list in browser
        # if res['cheapestOfferId'] != res['offers'][0]['offerId']: True

        #* convert prices 1.11 -> 111
        # kinguin.net/sales-manager-api/api/ - uses 111cents format // kinguin.net/esa/api/v1/ - uses 1.11euro format
        for offer in res['offers']:
            #OLD(Floating-point arithmetic error):   price = int(str(offer['price']*100).split('.')[0])
            price = round(offer['price'] * 100) # vs Decimal (here its same I guess https://stackoverflow.com/a/70261886/16156690)
            offer['price'] = price
                


        if settings.MY_ACC_NAME not in [offer['merchantName'] for offer in res['offers']]:
            raise exceptions.MerchantNotInOffersError(settings.MY_ACC_NAME) #double check





        #* dont use - notes in GOAL (cheapestOfferId is bettter)
        # merchants = [offer['merchantName'] for offer in res['offers']]
        # merchants_prices = [offer['price'] for offer in res['offers']]
        # if merchants[0] == settings.MY_ACC_NAME:
        #     return 'already best offer2'

        # print(res['offers'][0]['offerId'])    
        # print(res['cheapestOfferId'][0])

        cheapest_offer = next((offer for offer in res['offers'] if offer['offerId'] == res['cheapestOfferId'][0]), None)
        if not cheapest_offer:
            self.logger.critical('cheapestOfferId error')
            await sync_wapper_pushsafer_notification('KG dropping Warning', 'cheapestOfferId error', -1, 5)
            raise exceptions.CheapestOfferIdError('cheapest_offer is None')

        if cheapest_offer['price'] != res['offers'][0]['price']:
            self.logger.critical('cheapestOfferId error')
            await sync_wapper_pushsafer_notification('KG dropping Warning', 'cheapestOfferId error', -1, 5)
            raise exceptions.CheapestOfferIdError("cheapest_offer['price'] != res['offers'][0]['price']")

        lowest_price = next((offer['price'] for offer in res['offers'] if offer['offerId'] == res['cheapestOfferId'][0]), None)
        lowest_price -= 1 # notes down
        lowest_merchant = next((offer['merchantName'] for offer in res['offers'] if offer['offerId'] == res['cheapestOfferId'][0]), None)
        if lowest_price <= settings.MIN_POSSIBLE_PRICE:
            raise exceptions.MinPriceLimitError(f'minimum: {settings.MIN_POSSIBLE_PRICE}')

        #* btw here can be two or more lowest merchants! (check note lower)
        if lowest_merchant in settings.DO_NOT_DROP_MERCHANTS:
            raise exceptions.DoNotDropMerchantError(f'{lowest_merchant} is cheapestOffer')




        #* get my price from offer list
        my_price = next((offer['price'] for offer in res['offers'] if offer['merchantName'] == settings.MY_ACC_NAME), None)
        if not my_price:
            raise exceptions.PriceDropError(f'{settings.MY_ACC_NAME} not in offer2(price)') #double check


        #* min_price logic
        # .json: "636ffafe50184900019bcccc": "9999"
        min_price = int(self.min_prices_db.get(node_id, 1)) # keep in mind int vals can be None

        if min_price != 1:
            #* min_price overrides MAX_DROP calc
            if min_price > lowest_price:
                #    100 > 80
                raise exceptions.MinPriceTooHighError(f'{min_price}>{lowest_price}')
            else:
                self.logger.debug('min_price within limits')

        else:
            if my_price-lowest_price > settings.MAX_DROP:
                raise exceptions.PriceDropTooLargeError(f'{my_price-lowest_price}>{settings.MAX_DROP}')

        #* special drop merchants
        # it goes under min_price, MAX_DROP and MIN_POSSIBLE_PRICE
        #   BUT all checks with `lowest_price`` are done before lowering it! meaning this is only to drop to by SPECIAL_DROP_MERCHANTS cents
        # +dont do it under 1 euro
        if lowest_merchant in settings.SPECIAL_DROP_MERCHANTS and lowest_price > 100:
            lowest_price -= settings.SPECIAL_DROP_AMOUNT
        

        price_diff = f"({game['priceChangeCounter']}/3){my_price}->{lowest_price}({min_price})[{lowest_merchant}]"

        #* testing (remove after some time)
        if my_price < lowest_price:
            self.logger.warning('huh? - my_price < lowest_price')
            raise exceptions.OtherError(f'huh? - my_price < lowest_price - {price_diff} - {game['productId']}')
        

        params = {"kpcProductId": product_id, "price": str(lowest_price)}
        res = await fetch_with_validation(client, 'https://gateway.kinguin.net/sales-manager-api/api/v1/offers/calculations/priceAndCommission', model=schemas.PriceAndCommissionResponse, token_manager_with_headers=self.token_manager.HEADERS1, params=params)
        if not res:
            raise exceptions.ResponseError('PriceAndCommissionResponse')
        
        lowest_price_IWTR = res['priceIWTR']

        self.logger.info(f'{price_diff} - {game_link} - {product_name} - {node_id}')
        if not settings.DROPPING:
            return schemas.GameFuncResults(product_name, game_link, price_diff)

        #? I have to use this due to compatibility
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, sync_db_write, "INSERT INTO kg_logEdited VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (product_name,None,None,None,f'({game['priceChangeCounter']}){my_price}->{lowest_price}({min_price})[{lowest_merchant}]', lowest_merchant, None, self.start_time, datetime.now()))

        payload = json.dumps({"price": {"amount": str(lowest_price_IWTR), "currency": "EUR"}})
        res = await fetch_with_validation(client, f'https://gateway.kinguin.net/sales-manager-api/api/v1/offers/{node_id}', model=schemas.UpdatePriceResponse, token_manager_with_headers=self.token_manager.HEADERS1, data=payload, method='patch')
        
        if not res:
            self.logger.warning('Price Drop Error!')
            raise exceptions.ResponseError('UpdatePriceResponse')
        
        self.logger.info(f"price changed: {my_price}->{res['price']['amount']}")

        #* this doesnt feel necessary...
        # await sync_wapper_pushsafer_notification('KG dropping Warning', 'cheapestOfferId error', 0, 5)
        # #x todo this will raise, bcs its +-1c!
        # if lowest_price != res['price']['amount']:
        #     self.logger.critical('PriceIncorrectDrop price')
        #     raise exceptions.PriceIncorrectDrop('price')

        # if lowest_price_IWTR != res['priceIWTR']['amount']:
        #     self.logger.critical('PriceIncorrectDrop priceIWTR')
        #     raise exceptions.PriceIncorrectDrop('priceIWTR')


        return schemas.GameFuncResults(
            product_name,
            game_link,
            price_diff
        )


#* now to run:
# scp -r kg/auth.py kg/config.py kg/crud.py kg/exceptions.py kg/logger.py kg/main.py kg/schemas.py kg/utils.py kg/schemas  "myenb:/root/API/kg/"
# scp -r kg_apiNEW.py uv.lock pyproject.toml "myenb:/root/API/"
# uv sync
# (possibly new .db and .log)
# edit .env
# python3 kg_apiNEW.py -d true

#* dev:
# python3 kg_apiNEW.py
# (+git restore kg/1/KG_min_prices_db.json)

#* preview:
# cp {kg_apiNEW.py,uv.lock,pyproject.toml} marketplace-price-adjuster-preview
# cp -r {kg/auth.py,kg/config.py,kg/crud.py,kg/exceptions.py,kg/logger.py,kg/main.py,kg/schemas.py,kg/utils.py,kg/schemas} marketplace-price-adjuster-preview/kg
# delete bottom of main.py
# opencode: "check for sensitive information"

#todo make it public!

#todo MID:

#todo make it into gh workflow?

#todo the link booster gives to logs is useless - make custom like in hlidani

#todo logger is sync
# switch to loguru
# + integrate pushsafer in to it (automatic notifications for error/critical - not like now)
# mainly I just wanna use loguru

#todo logger: 
# filter sensitive data
# limit max msg size (like res.text)

#todo cheapestOfferId is an array of cheapest offers(can be more) - make containment test
# lots of logic would have to be changed, >1 of lowest_price, cheapest_offer ext. would be usefull to have them in list for further improvements
# do it later

#todo possible idea
# I can see how much keys are available total - based on that I can drops


#todo LOW:

#todo use postgresql
#todo min_prices_db refresh every Xmin
#todo use schedule.every(5) (or AsyncIOScheduler for async?)
#todo keyboard interrupt is logged as normal error
#todo integrate pushsafer into logger itself


#todo IGNORE: