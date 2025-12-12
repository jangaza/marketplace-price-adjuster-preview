import asyncio
import datetime
import json
import logging
import os
import sqlite3
import sys
from asyncio import Semaphore
from unittest.mock import Mock

import pytest


@pytest.fixture
def mock_client():
    # return Mock()
    return 'x'

@pytest.fixture
def mock_logger():
    return Mock(spec=logging.Logger)

@pytest.fixture
def min_prices_db(): #todo
    return {}




@pytest.fixture(scope="function")
def game_response():
    with open(r'kg/schemas/GameResponse.json', 'r', encoding="utf-8") as f:
        game_response = json.load(f)['_embedded']['offerList'][0]
        return game_response 

@pytest.fixture(scope="function") #, autouse=True
def product_response():
    with open(r'kg/schemas/ProductResponse.json', 'r', encoding="utf-8") as f:
        product_response = json.load(f)
        return product_response 

@pytest.fixture(scope="function")
def priceandcommission_response():
    with open(r'kg/schemas/PriceAndCommissionResponse.json', 'r', encoding="utf-8") as f:
        priceandcommission_response = json.load(f)
        return priceandcommission_response 

@pytest.fixture(scope="function")
def updateprice_response():
    with open(r'kg/schemas/UpdatePriceResponse.json', 'r', encoding="utf-8") as f:
        updateprice_response = json.load(f)
        return updateprice_response 



@pytest.fixture
def mock_db(): #todo use crud.py
    conn = sqlite3.connect(':memory:')


    c = conn.cursor()

    c.execute("""
        CREATE TABLE kg_logEdited (
            nameProduct blob,
            myPrice integer,
            lowestPrice integer,
            priceChangeTo integer,
            priceChangeToDPH null,
            lowestName blob,
            success blob,
            startDate text,
            date text
            )
    """)

    return conn















# #! not in use
# from collections import namedtuple

# @pytest.fixture
# def cli_arguments():
#     # which_api, DATABASES_PATH, do_not_drop_merchants, my_acc_name = parse_arguments() #todo mock this
#     which_api = '1'
#     DATABASES_PATH = 'kg/1/'
#     my_acc_name = 'x'
#     DO_NOT_DROP_MERCHANTS = 'x'
#     Args = namedtuple('Args', 'which_api DATABASES_PATH my_acc_name DO_NOT_DROP_MERCHANTS')
#     return Args(which_api, DATABASES_PATH, my_acc_name, DO_NOT_DROP_MERCHANTS)
#     # return namedtuple(which_api, DATABASES_PATH, my_acc_name, DO_NOT_DROP_MERCHANTS) #todo

# @pytest.fixture
# def headers(cli_arguments):
#     print(cli_arguments)

#     token = decrypt_api_token(cli_arguments.DATABASES_PATH+'kg_data_encrypted.txt')
#     if not token:
#         raise ValueError
#     payload4tokenRefresh = token[0:125]

#     token = refresh_access_token(payload4tokenRefresh, cli_arguments.DATABASES_PATH)
#     token2 = token[-32::]


#     return [{'Content-Type' : 'application/json', 'Authorization' : 'Bearer ' + token}, {'X-Api-Key': token2}] #todo think about this














#! EXAMPLE
#* one way of monkeypatching client.send() with custom json response
# this is quite simple, but you get less control, you cannot (easily, technically you can but...) specify which request url should return which json
# for this pytest_httpx/responses is better - check notes about pytest_httpx why its good/needed

# @pytest.fixture
# def mock_successful_response(product_response):
#     class MockResponse: # class is needed bcs in my code I use res = res.json()
#         def raise_for_status(self):
#             return self
            
#         def json(self):
#             # return {
#             #     "results": [{
#             #         "id": "123",
#             #         "name": "Test Game",
#             #         "price": {"amount": "10.00"}
#             #     }]
#             # }
#             return product_response # fixture with json data
#     return MockResponse()

# from httpx import Client

# @pytest.fixture
# def mock_request(monkeypatch, mock_successful_response):
#     def mock_send(*args, **kwargs):
#         return mock_successful_response
    
#     monkeypatch.setattr(Client, "send", mock_send) #? better then mocking whole fetch_with_validations func

