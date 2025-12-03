
import asyncio
import time

from kg.logger import send_pushsafer_notification, user_logger
from kg.main import KinguinPriceManager

if __name__ == '__main__':

    logger = user_logger()
    sleep_time = 60*13

    while True:
        try:
            manager = KinguinPriceManager(logger)
            while True:
                asyncio.run(manager.main())
                time.sleep(sleep_time)
                logger.info(f'waiting {sleep_time}')
        except BaseException:
            try:
                logger.critical("GLOBAL unhandled exception (sleeping 10min)", exc_info=True)
                send_pushsafer_notification('whole KG dropping Error', 'GLOBAL unhandled exception', 0, 5)
            except:
                print('BaseException Error!!')
            time.sleep(60*10)