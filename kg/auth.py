import threading
import time
from functools import cached_property
from getpass import getpass

import httpx

from kg.config import settings
from kg.logger import user_logger
from kg.utils import read_write_file

logger = user_logger()



class TokenManager:

    def __init__(self):
        self._last_refresh: float = 0
        self._cached_token: str = "initial" #todo cachetools with TTLCache would be cleaner
        self._token_lock = threading.RLock() # reentrant locking - same thread can access it multiple times (no deadlock)
        self._DECRYPTION_PASSWORD = settings.DECRYPTION_PASSWORD if settings.DECRYPTION_PASSWORD else getpass('password: ')

    @cached_property #? better then using init
    def _get_decrypted_token(self) -> tuple[str, str]:
        token = self.decrypt_api_token(settings.DATABASES_PATH+'kg_data_encrypted.txt', self._DECRYPTION_PASSWORD)
        if not token:
            raise ValueError('not token') #todo better error name/type
        return token[0:89], token[-32::]

    @property
    def HEADERS1(self) -> dict: # use APScheduler() or something like in flask?
        with self._token_lock: #? not tested
            if time.time() - self._last_refresh > 50:
                #todo while True: + logger
                self._cached_token = self.refresh_access_token(self._get_decrypted_token[0])
                self._last_refresh = time.time()
        return {'Content-Type' : 'application/json', 'Authorization' : f'Bearer {self._cached_token}'}

    @property
    def HEADERS2(self) -> dict: # it has to be property
        return {'X-Api-Key': self._get_decrypted_token[1]}


    def refresh_access_token(self, payload4tokenRefresh: str) -> str | None:
        # there has been change, before I would generate refresh_token, and with grant_type=refresh_token I would get access token (refresh_token was long lived-few months I guess)
        # now there is only access token, generated with client_id and client_secret

        #checkout later: https://docs.pydantic.dev/latest/concepts/pydantic_settings/#secrets

        try:
            # res = fetch_with_validation() -- that is async and uses session/client from AsyncClient
            res = httpx.post('https://id.kinguin.net/auth/token', data=f'grant_type=client_credentials&{payload4tokenRefresh}', headers={'Content-Type': 'application/x-www-form-urlencoded'})
            res = res.raise_for_status().json()
            access_token = res['access_token']
        except Exception as e:
            logger.error('cannot refresh token', exc_info=True)
            raise

        return access_token


    def decrypt_api_token(self, file_name: str, decryption_password: str | None = None) -> str | None:
        import base64
        from getpass import getpass
        
        from cryptography.fernet import Fernet
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

        encrypted_api_token = read_write_file(file_name, 'r', file_type='binary') #todo why tf its binary?
        if not encrypted_api_token:
            return

        salt = b"b'\\x97\\x8e\\xf3\\xa5vX\\t\\xf9\\xe0\\xdf\\xbd\\xe0\\xd9\\xc3\\xcb\\xed'"

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=390000, # jakoby v tomhle prikladu tu mohlo byt 1, ale proc ne...   opravdu?
        )
        if decryption_password:
            return str(Fernet(base64.urlsafe_b64encode(kdf.derive(str(decryption_password).encode()))).decrypt(encrypted_api_token).decode())
        return str(Fernet(base64.urlsafe_b64encode(kdf.derive(str(getpass()).encode()))).decrypt(encrypted_api_token).decode())

        # decrypted_api_token = str(decrypted_api_token.decode())
        # return decrypted_api_token