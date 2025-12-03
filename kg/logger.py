import logging
import time
from logging.handlers import RotatingFileHandler
from typing import Literal

import httpx

from .config import settings

# https://docs.python.org/3/howto/logging.html#when-to-use-logging - logging lvls






def create_file_handler(logger: logging.Logger) -> logging.Logger:
    #? Create a file handler for writing to the log file
    file_handler = RotatingFileHandler(f'log.log', encoding='utf-8', maxBytes=int(200*1024*1024), backupCount=5) #todo should I disable while deployed on gcp? (it is RotatingFileHandler, so it doesnt concern me)
    file_handler.setLevel(logging.DEBUG)


    #? Set the formatter for the handler
    #? https://docs.python.org/3/library/logging.html#logrecord-attributes
    # log_format = '%(lineno)d;%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    log_format = '%(asctime)s - %(levelname)s %(name)s - %(filename)s(%(module)s|%(lineno)d): %(funcName)s - %(message)s' #todo check logs, if module is same as filename, then detelete module
    formatter = logging.Formatter(log_format) #datefmt='%H:%M:%S'
    file_handler.setFormatter(formatter)

    #? add handler to the loggers
    logger.addHandler(file_handler)

    return logger



def filter_sensitive_data(sensitive_values: list):
    #x todo
    for val in sensitive_values:
        if val in x:
            return False



def user_logger():

    # Create a logger and set its level
    logger = logging.getLogger('user_logger') #__name__

    # logger.handlers.clear() --- prevents multiple handler creation
    if logger.handlers != []: #? this ensures not to create duplicate handlers, if logger already exists: return it
        # print('logger already exists')
        return logger
    

    logger.setLevel(logging.DEBUG) #? everything above DEBUG will be logged


    logger = create_file_handler(logger)


    #? Create a console handler for printing log messages to the console
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)

    #? Set the formatter for the handler
    log_format = '%(asctime)s - %(message)s'
    formatter = logging.Formatter(log_format, datefmt='%H:%M:%S')
    console_handler.setFormatter(formatter)

    logger.addHandler(console_handler)


    # logging.getLogger('passlib').setLevel(logging.ERROR) #? this suppresses logging error bug in bcrypt.py
    return logger




# hard copy-paste from email_summary.py
def send_pushsafer_notification(
        # image_base64: str = 'None', #str=base64 (btw base64 does not work with typing?!)
        title: str = 'title',
        msg: str = 'msg',
        priority: Literal[-2, -1, 0, 1, 2] = 0,
        icon: int = 34
        ):
    """
    Args:
        priority: The priority level(s) of the notification (push notifications, Do Not Discturb, Critical Alerts). https://www.pushsafer.com/en/pushapi_ext#API-PR
        icons: Sadly they only display in the app... https://www.pushsafer.com/en/pushapi#api-icon

    """
    priority = 0 # disabled for now - to prevent missclick
    print('sending pushsafer msg in 2sec')
    time.sleep(2) # for manual KeyboardInterrupt

    colours = ['#77fc03', '#77fc03', '#fce803', '#fc0303', '#fc0303'] #green, green, yellow, red, red

    url = 'https://www.pushsafer.com/api'
    post_fields = {
        "t": title,
        "m": msg,
        "k" : settings.PUSHSAFER_TOKEN,
        "d" : '0',
        # "p": 'data:image/png;base64,' + image_base64,
        "v": '3',  # vibration: it works only sometimes - i think it only works when you open app...
        "pr": str(priority),
        "i": str(icon),
        "c": colours[priority+2], #? only shown in app https://www.pushsafer.com/en/pushapi_ext#API-C
        # "ao": 'enb_api.py|kg_api.py|g2a_api.py|ALL|SHUTDOWN',
        # "a": '1'

    }

    response = httpx.post(url, data=post_fields)
    return response
