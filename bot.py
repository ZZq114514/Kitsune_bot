import os
import botpy
from botpy.message import Message
from plugins.bot_client import ambiguity_reply_handler, team_command, player_command
from botpy.ext.cog_yaml import read
import asyncio

config = read(os.path.join(os.path.dirname(__file__), "config.yaml"))

class KitsuneBot(botpy.Client):
    async def _dispatch(self, message: Message) -> None:
        # 先看是不是消歧的编号回复（裸数字不带指令前缀），再按指令分发
        handlers = [ambiguity_reply_handler, team_command, player_command]
        for handler in handlers:
            if await handler(api=self.api, message=message):
                return

    # 处理群聊的at
    async def on_group_at_message_create(self,message: Message):
        await self._dispatch(message)

    # 处理频道的at
    async def on_at_message_create(self,message: Message):
        await self._dispatch(message)

if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    intents = botpy.Intents(public_messages=True, public_guild_messages=True)
    client = KitsuneBot(intents=intents)

    client.run(appid=config["appid"], secret=config["secret"])
