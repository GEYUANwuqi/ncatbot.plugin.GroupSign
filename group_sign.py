import asyncio
import random
import datetime
import threading
from ncatbot.plugin_system import NcatBotPlugin
from ncatbot.plugin_system import command_registry, filter_registry
from ncatbot.plugin_system.builtin_mixin.config_mixin import Config
from ncatbot.core import BaseMessageEvent
from ncatbot.utils import get_log, run_coroutine


LOG = get_log("GroupSign")


class GroupSign(NcatBotPlugin):
    name = "GroupSign"
    version = "2.0.0"
    author = "物起"
    description = "自动在指定群进行每日打卡"

    async def on_load(self) -> None:
        self.register_config("group_list", [""], value_type=list[str])
        self.monitor_thread = threading.Thread(target=self._run_monitor_loop, daemon=True) # 守护线程
        self.monitor_thread.start()
        LOG.info("GroupSign调度器已启动")

    def _run_monitor_loop(self) -> None:
        """在线程中运行异步监控循环"""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self.schedule_loop())
        finally:
            self.loop.close()

    async def group_sign(self) -> None:
        LOG.info("开始执行群打卡任务")
        delay = random.uniform(0.1, 0.8)
        LOG.info(f"随机延迟{delay}秒")
        await asyncio.sleep(delay)
        for group_id in self.config["group_list"]:
            LOG.info(f"在群{group_id}进行打卡")
            await self.api.set_group_sign(group_id)

    async def schedule_loop(self):
        """异步睡眠机制实现的定时任务循环"""
        while True:
            # 计算到下一个0点的时间间隔
            now = datetime.datetime.now()
            next_run = now.replace(hour=0, minute=0, second=0, microsecond=0) + datetime.timedelta(days=1)
            sleep_seconds = (next_run - now).total_seconds()
            # 等待到下一个0点
            LOG.info(f"等待到下一个0点，距离{sleep_seconds}秒")
            await asyncio.sleep(sleep_seconds)
            # 执行打卡任务
            await self.group_sign()
            # 避免立即重复执行，增加一个小延迟
            await asyncio.sleep(1)

    @command_registry.command("sign_add", description="从打卡列表中添加群组")
    @filter_registry.admin_filter
    async def sign_add(self, event: BaseMessageEvent, group_id: str) -> None:
        """添加群组到打卡列表"""
        if group_id in self.config["group_list"]:
            await event.reply(f"群 {group_id} 已在打卡列表中")
            return
        group_list:list = self.config["group_list"]
        group_list.append(group_id)
        configs = self.get_registered_configs()
        config: Config = configs["group_list"]
        oldvalue, newvalue = config.update(group_list)
        if config.on_change:
            run_coroutine(config.on_change, oldvalue, newvalue)
        LOG.info(f"已添加群 {group_id} 到打卡列表")
        await event.reply(f"已添加群 {group_id} 到打卡列表\n当前打卡列表{self.config['group_list']}")

    @command_registry.command("sign_remove", description="从打卡列表中移除群组", aliases=["sign_rm"])
    @filter_registry.admin_filter
    async def sign_remove(self, event: BaseMessageEvent, group_id: str) -> None:
        """从打卡列表中移除群组"""
        if group_id not in self.config["group_list"]:
            await event.reply(f"群 {group_id} 不在打卡列表中")
            return
        group_list:list = self.config["group_list"]
        group_list.remove(group_id)
        configs = self.get_registered_configs()
        config: Config = configs["group_list"]
        oldvalue, newvalue = config.update(group_list)
        if config.on_change:
            run_coroutine(config.on_change, oldvalue, newvalue)
        LOG.info(f"已从打卡列表中移除群 {group_id}")
        await event.reply(f"已从打卡列表中移除群 {group_id}\n当前打卡列表{self.config['group_list']}")

    @command_registry.command("sign_clear", description="清空打卡列表")
    @filter_registry.admin_filter
    async def sign_clear(self, event: BaseMessageEvent) -> None:
        """清空打卡列表"""
        configs = self.get_registered_configs()
        config: Config = configs["group_list"]
        oldvalue, newvalue = config.update([])
        if config.on_change:
            run_coroutine(config.on_change, oldvalue, newvalue)
        LOG.info("已清空打卡列表")
        await event.reply(f"已清空打卡列表\n当前打卡列表{self.config['group_list']}")

    @command_registry.command("sign_list", description="查看打卡列表")
    @filter_registry.admin_filter
    async def sign_list(self, event: BaseMessageEvent) -> None:
        """显示当前打卡群列表"""
        group_list = self.config["group_list"]
        if not group_list:
            await event.reply("当前打卡列表为空")
            return
        reply_text = f"当前打卡列表：\n{group_list}"
        await event.reply(reply_text)
