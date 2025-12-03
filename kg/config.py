from typing import Literal

from pydantic import AliasChoices, Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_ignore_empty=True, # Ignore environment variables where the value is an empty string. Default to `False`.
        extra='ignore',
        cli_parse_args=True # doesnt work with pytest!
    )
    ENVIRONMENT: str
    PUSHSAFER_TOKEN: str
    DECRYPTION_PASSWORD: str | None = None

    WHICH_API: Literal["1", "2"] = Field(default="1", validation_alias=AliasChoices('w'))
    DROPPING: bool = Field(default=False, validation_alias=AliasChoices('d')) # price and booster changes

    START_PAGE: int = 0 # for debugging
    SIZE_PER_TASK: int = Field(default=200, min=1, max=2000)
    
    MIN_POSSIBLE_PRICE: int = 40 # 40 cents
    MAX_DROP: int = 18 # maximum price drop, min_price overrides this

    SPECIAL_DROP_MERCHANTS: list[str] = []
    SPECIAL_DROP_AMOUNT: int = 5

    # booster:
    MAX_BID: int = 10
    MIN_BUYBUTTONPROBABILITY: int = 40

    @computed_field
    @property
    def DATABASES_PATH(self) -> str:
        if self.WHICH_API == "1":
            return "kg/1/" #todo use pathlib
        return "kg/2/"

    @computed_field
    @property
    def MY_ACC_NAME(self) -> str:
        if self.WHICH_API == "1":
            return "Key_Imperium"
        else:
            return "HotKeys"


    DO_NOT_DROP_MERCHANTS: list[str] = []
    def model_post_init(self, __context) -> None:
        # if self.WHICH_API == "1":
        #     self.DO_NOT_DROP_MERCHANTS.append("HotKeys")
        # else:
        #     self.DO_NOT_DROP_MERCHANTS.append("Key_Imperium")
        self.DO_NOT_DROP_MERCHANTS.append("HotKeys")
        self.DO_NOT_DROP_MERCHANTS.append("Key_Imperium")


settings = Settings()
