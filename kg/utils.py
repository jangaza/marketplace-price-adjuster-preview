# from kg.config import settings #cannot use bcs circular import
import argparse
import asyncio
import json
import sqlite3
import time
import traceback
from asyncio import CancelledError, Semaphore
from datetime import datetime
from functools import wraps
from typing import Any, Literal

# import schedule
import httpx
import pydantic
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, stop_after_delay, wait_fixed, wait_random_exponential

from kg.logger import send_pushsafer_notification, user_logger

from .config import settings

logger = user_logger()

def read_write_file(file_name: str, mode: Literal['r', 'w'] = 'r', input_content: str | bytes | None = None, file_type: Literal['str', 'json', 'binary'] = 'str') -> str | None:
    
    match file_type: # just for fun
        case 'str':
            encoding = 'utf-8'
        case 'json' | 'binary':
            encoding = None

    try:
        with open(file_name, mode, encoding=encoding) as f:
            if mode == 'r':
                if file_type == 'json':
                    content = json.load(f)
                else:
                    content = f.read()

            elif mode == 'w':
                content = f.write(input_content) # num of chars written to the file.

        return content

    except FileNotFoundError:
        logger.error(f"FileNotFoundError - {file_name}")
    except PermissionError:
        logger.error(f'PermissionError - {file_name}')
    except Exception:
        logger.error("unhandled error", exc_info=True)

    return None    





def sync_dl_min_prices_db():
    import subprocess
    return subprocess.check_output([
        'scp', '-r',
        f'myenb:/root/API/kg/1/KG_min_prices_db.json',
        f'kg/1/KG_min_prices_db.json'
    ])



def sync_db_write(query, items):
    # easier to use as a func
    with sqlite3.connect(f'{settings.DATABASES_PATH}/DATABASE.db') as conn:
        cursor = conn.cursor()
        cursor.execute(query, items)


# until I use loguru, use this
async def sync_wapper_pushsafer_notification(*args):
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, send_pushsafer_notification, *args)



# from typing import Any, Callable, TypeVar

# T = TypeVar('T')

# #* not in use, old style
# def main_exception_handler(job_func: Callable[..., Any]) -> Callable[..., Any] | None: #? Callable[..., T]  =  "a function taking any arguments, returning type T"
#     #x todo use tenacity
#     @wraps(job_func) #? Preserves original function metadata (ex. docstring)
#     async def inner(*args: Any, **kwargs: dict[str, Any]) -> Callable[..., Any] | None: # pyright: ignore[reportAny]           
#         try:
#             return await job_func(*args, **kwargs) # pyright: ignore[reportAny]    fuck the pyright here, later check it
#         except Exception:
#             logger.critical("unhandled exception - exiting", exc_info=True)
#             return None
#     return inner



@retry(
    wait=wait_fixed(4)+wait_random_exponential(multiplier=1, max=3),
    stop=(
        stop_after_attempt(3) |
        stop_after_delay(20)
    ),
    before_sleep=lambda retry_state: logger.debug(
        f'retry attempt {retry_state.attempt_number} - error: {retry_state.outcome.exception()}'
    ),
    # retry_error_callback=lambda state: (None, 601) # this should return (from the func) None - instead of raising the exception (reraise=True,)
)
async def fetch_with_validation(
    client: httpx.AsyncClient,
    url: str,
    model: BaseModel = None,
    token_manager_with_headers = None,
    # headers: dict[str, str] | None = None,
    data: dict | None = None, # isnt this headers also? - no
    params: dict | None = None,
    method: Literal['get', 'patch', 'post'] = 'get',
    test = None
    ) -> dict[Any, Any] | None:
    
    logger.debug('fetch_with_validation')

    # easier to put it here, only fetch_with_validation uses headers anyway
    loop = asyncio.get_running_loop()
    headers = await loop.run_in_executor(None, lambda: token_manager_with_headers)


    res = None
    try:
        # httpx.AsyncHTTPTransport(retries=5):
        # Up to 5 automatic retries for network issues (HTTPTransport)
        # THEN if those succeed but you get a bad status code
        # THEN your manual retry loop tries again (with everything above)
        # test that! fastapi or flask...


        request = client.build_request(method, url, headers=headers, params=params, data=data)
        res = await client.send(request)

        res = res.raise_for_status().json()


        #* validate json response
        if not model:
            return res
    
        model.model_validate(res) # it raises pydantic.ValidationError - except catches it
        # validate_request(model, res)
        return res

    except httpx.HTTPStatusError: #? raised by .raise_for_status() for non 2xx
        logger.warning("httpx.HTTPStatusError", exc_info=True) # bcs of this there may be credentials exposed in logs, only bcs pydantic.ValidationError I think
    except httpx.RequestError: #? other errors
        logger.warning("httpx.RequestError", exc_info=True)
    except pydantic.ValidationError:
        logger.warning("pydantic.ValidationError")


    except Exception:
        logger.error("UNHANDLED ERROR", exc_info=True)
    
    try:
        logger.error(f'{res.text=}') # pyright: ignore[reportOptionalMemberAccess]
    except AttributeError:
        logger.error('cannot log res.text')

    return None




















# #* load env
# #https://docs.pydantic.dev/latest/concepts/pydantic_settings/ + DOTENV
# #! use pydantic


# #todo move to config.py
# class Config():
#     # I could use load_dotenv() but bcs of comlexity(and possible problems) of managing booleans, I will do it here once
#     config = dotenv_values(".env")
#     ENV: Literal['dev', 'prod'] = config['ENV']
#     # REDIS_QUEUE_ENABLED = True if config['REDIS_QUEUE_ENABLED'].lower() == 'true' else False
#     # SECRET_KEY = config['SECRET_KEY']

# #! VS / +

# #todo
# # class PwdAction(argparse.Action):

# #      def __call__(self, parser, namespace, values, option_string=None):
# #          mypass = getpass.getpass()
# #          setattr(namespace, self.dest, mypass)

# # parser = argparse.ArgumentParser()
# # parser.add_argument('-f', action=PwdAction, nargs=0)
# # https://stackoverflow.com/questions/29948567/how-to-suppress-the-display-of-passwords

def parse_arguments() -> tuple[int, str, list, str]:
    raise Exception('deprecated')
    #! deprecated, use pydantic settings
    parser = argparse.ArgumentParser()

    #? '-'/'--' makes it optional, you cannot use short and long form if its not '-'/'--'
    _=parser.add_argument('--number', type=int, choices=[1, 2], default=1, help="Which api to use")
    # _=parser.add_argument('number', type=int, choices=[1, 2], help="Which api to use")
    _=parser.add_argument('-d', '--dropping', action='store_true', help="Enable dropping price")

    args = parser.parse_args()
    logger.debug(f'Arguments: {args}')


    do_not_drop_merchants = []

    if args.number == 1: # pyright: ignore[reportAny]
        which_api = '1'
        DATABASES_PATH = 'kg/1/'
        my_acc_name = 'Key_Imperium'
        # my_other_acc_name = 'HotKeys' #? I do not want to drop price if this is lowestName
        do_not_drop_merchants.append('HotKeys')
    elif args.number == 2: # pyright: ignore[reportAny]
        which_api = '2'
        DATABASES_PATH = 'kg/2/' #todo I dont like this, .env with config.py should be better
        my_acc_name = 'HotKeys'
        # my_other_acc_name = 'Key_Imperium'
        do_not_drop_merchants.append('Key_Imperium')
    else:
        raise ValueError(f"Invalid args.number: {args.number}") #? bcs pylance angry  # pyright: ignore[reportAny]
    
    return which_api, DATABASES_PATH, do_not_drop_merchants, my_acc_name
