import logging
from decouple import config
from pathlib import Path
from typing import Optional
from omnimodkit.ai_config import AIConfig
from bot.rp_bot.bot import get_rp_bot
from bot.models.config import (
    TGConfig,
    BotConfig,
    DefaultChatModes,
    LocalizerTranslations,
)
from bot.telegram.bot import TelegramBot


def parse_handle_list(raw_handles: str) -> Optional[list[str]]:
    handles = [handle.strip() for handle in raw_handles.split(",")]
    handles = [handle for handle in handles if handle]
    if not handles or "*" in handles:
        return None
    return handles


def get_db_uri(
    db_user: Optional[str] = None,
    db_password: Optional[str] = None,
    db_host: Optional[str] = None,
    db_port: Optional[str] = None,
    db_name: Optional[str] = None,
    db_ssl_ca_file: Optional[str] = None,
    db_ssl_cert_file: Optional[str] = None,
    db_ssl_key_file: Optional[str] = None,
) -> str:
    db_user = db_user if db_user is not None else config("DB_USER")
    db_password = db_password if db_password is not None else config("DB_PASSWORD")
    db_host = db_host if db_host is not None else config("DB_HOST")
    db_port = db_port if db_port is not None else config("DB_PORT")
    db_name = db_name if db_name is not None else config("DB_NAME")
    db_ssl_ca_file = db_ssl_ca_file or config("DB_SSL_CA_FILE", default="")
    db_ssl_cert_file = db_ssl_cert_file or config("DB_SSL_CERT_FILE", default="")
    db_ssl_key_file = db_ssl_key_file or config("DB_SSL_KEY_FILE", default="")

    query_params = []
    if db_ssl_ca_file or db_ssl_cert_file or db_ssl_key_file:
        query_params.append("tls=true")
    if db_ssl_ca_file:
        query_params.append(f"tlsCAFile={db_ssl_ca_file}")
    if db_ssl_cert_file:
        query_params.append(f"tlsCertificateKeyFile={db_ssl_cert_file}")
    elif db_ssl_key_file:
        query_params.append(f"tlsCertificateKeyFile={db_ssl_key_file}")

    db_uri = "mongodb://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}".format(
        db_user=db_user,
        db_password=db_password,
        db_host=db_host,
        db_port=db_port,
        db_name=db_name,
    )
    if query_params:
        db_uri += "?" + "&".join(query_params)
    return db_uri


def main():
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )

    config_dir = Path(__file__).parent.resolve() / "config"
    telegram_bot_config = TGConfig.load(config_dir / "tg_config.yaml")
    bot_config = BotConfig.load(config_dir / "bot_config.yaml")
    default_chat_modes = DefaultChatModes.load(config_dir / "default_chat_modes.yaml")
    translations = LocalizerTranslations.load(
        config_dir / "localizer_translations.yaml"
    )
    ai_config = AIConfig.load(config_dir / "ai_config.yaml")

    db_uri = get_db_uri()

    rp_bot = get_rp_bot(
        db_uri=db_uri,
        openai_api_key=config("OPENAI_API_KEY"),
        translations=translations,
        default_chat_modes=default_chat_modes,
        ai_config=ai_config,
        bot_config=bot_config,
        allowed_handles=parse_handle_list(config("ALLOWED_HANDLES", "")),
        admin_handles=parse_handle_list(config("ADMIN_HANDLES", "")),
        logger=logging.getLogger("RPBot"),
    )

    tg_bot = TelegramBot(
        telegram_token=config("TELEGRAM_BOT_TOKEN"),
        bot=rp_bot,
        telegram_bot_config=telegram_bot_config,
    )
    tg_bot.run()


if __name__ == "__main__":
    main()
