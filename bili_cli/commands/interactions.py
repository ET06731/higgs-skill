"""Video interaction commands."""

from __future__ import annotations

import click

from .. import payloads
from . import common


@click.command()
@click.argument("bv_or_url")
@click.option("--undo", is_flag=True, help="取消点赞。")
@common.structured_output_options
def like(bv_or_url: str, undo: bool, as_json: bool, as_yaml: bool):
    """点赞视频。"""
    from .. import client

    output_format = common.resolve_output_format(as_json=as_json, as_yaml=as_yaml)
    cred = common.require_login(require_write=True)
    bvid = common.extract_bvid_or_exit(bv_or_url)

    common.run_or_exit(client.like_video(bvid, credential=cred, undo=undo), "操作失败")
    payload = payloads.action_result("unlike" if undo else "like", bvid=bvid, undo=undo)

    def render() -> None:
        if undo:
            common.console.print(f"[yellow]👎 已取消点赞: {bvid}[/yellow]")
        else:
            common.console.print(f"[green]👍 已点赞: {bvid}[/green]")

    if common.emit_or_print(payload, output_format, render):
        return


@click.command()
@click.argument("bv_or_url")
@click.option("--num", "-n", default=1, type=click.IntRange(1, 2), help="投币数量 (1 或 2)。")
@common.structured_output_options
def coin(bv_or_url: str, num: int, as_json: bool, as_yaml: bool):
    """给视频投币。"""
    from .. import client

    output_format = common.resolve_output_format(as_json=as_json, as_yaml=as_yaml)
    cred = common.require_login(require_write=True)
    bvid = common.extract_bvid_or_exit(bv_or_url)

    common.run_or_exit(client.coin_video(bvid, credential=cred, num=num), "投币失败")
    payload = payloads.action_result("coin", bvid=bvid, coins=num)

    def render() -> None:
        common.console.print(f"[green]🪙 已投 {num} 枚硬币: {bvid}[/green]")

    if common.emit_or_print(payload, output_format, render):
        return


@click.command()
@click.argument("bv_or_url")
@common.structured_output_options
def triple(bv_or_url: str, as_json: bool, as_yaml: bool):
    """一键三连（点赞 + 投币 + 收藏）。"""
    from .. import client

    output_format = common.resolve_output_format(as_json=as_json, as_yaml=as_yaml)
    cred = common.require_login(require_write=True)
    bvid = common.extract_bvid_or_exit(bv_or_url)

    result = common.run_or_exit(client.triple_video(bvid, credential=cred), "三连失败")
    parts = []
    if result.get("like"):
        parts.append("👍 点赞")
    if result.get("coin"):
        parts.append("🪙 投币")
    if result.get("multiply") or result.get("fav"):
        parts.append("⭐ 收藏")
    payload = payloads.action_result(
        "triple",
        bvid=bvid,
        result={
            "like": bool(result.get("like")),
            "coin": bool(result.get("coin")),
            "favorite": bool(result.get("multiply") or result.get("fav")),
        },
    )

    def render() -> None:
        common.console.print(f"[green]🎉 一键三连成功: {bvid}[/green]")
        if parts:
            common.console.print(f"[dim]  {' + '.join(parts)}[/dim]")

    if common.emit_or_print(payload, output_format, render):
        return


@click.command()
@click.argument("uid", type=int)
@click.option("--yes", is_flag=True, help="跳过确认，直接取消关注。")
@common.structured_output_options
def unfollow(uid: int, yes: bool, as_json: bool, as_yaml: bool):
    """取消关注某个 UP（按 UID）。"""
    from .. import client

    output_format = common.resolve_output_format(as_json=as_json, as_yaml=as_yaml)

    cred = common.require_login(require_write=True)

    if not yes:
        confirmed = click.confirm(f"确认取消关注 UID={uid} 吗？", default=False)
        if not confirmed:
            common.console.print("[yellow]已取消操作[/yellow]")
            return

    common.run_or_exit(
        client.unfollow_user(uid=uid, credential=cred),
        "取消关注失败",
    )

    payload = payloads.action_result("unfollow", uid=uid)

    def render() -> None:
        common.console.print(f"[green]✅ 已取消关注 UID={uid}[/green]")

    if common.emit_or_print(payload, output_format, render):
        return


@click.command()
@click.argument("bv_or_url")
@click.argument("message")
@click.option("--root", type=int, default=None, help="回复的根评论 rpid（二级以上评论使用）。")
@click.option("--parent", type=int, default=None, help="回复的父评论 rpid。")
@common.structured_output_options
def comment(bv_or_url: str, message: str, root: int | None, parent: int | None, as_json: bool, as_yaml: bool):
    """在视频评论区发表评论。

    用法: bili comment BV1xxx "评论内容"
          bili comment BV1xxx "回复内容" --root 123456 --parent 789012
    """
    from .. import client

    output_format = common.resolve_output_format(as_json=as_json, as_yaml=as_yaml)
    cred = common.require_login(require_write=True)
    bvid = common.extract_bvid_or_exit(bv_or_url)

    v = client.video.Video(bvid=bvid)
    info = client.run_or_exit(client._call_api("获取视频信息", v.get_info()), "获取视频信息失败")
    aid = info.get("aid")
    if not aid:
        common.console.print("[red]无法获取视频 aid[/red]")
        return

    result = client.run_or_exit(
        client.post_comment(text=message, oid=aid, type_=1, root=root, parent=parent, credential=cred),
        "发表评论失败",
    )

    rpid = result.get("rpid", "unknown")
    payload = payloads.action_result("comment", bvid=bvid, rpid=rpid, message=message)

    def render() -> None:
        common.console.print(f"[green]💬 评论已发布: {bvid}[/green]")
        common.console.print(f"[dim]  rpid: {rpid}[/dim]")

    if common.emit_or_print(payload, output_format, render):
        return


@click.command()
@click.argument("bv_or_url")
@click.argument("rpid", type=int)
@click.option("--undo", is_flag=True, help="取消点赞。")
@common.structured_output_options
def comment_like(bv_or_url: str, rpid: int, undo: bool, as_json: bool, as_yaml: bool):
    """点赞视频下的评论。

    用法: bili comment-like BV1xxx 123456789
    """
    from .. import client

    output_format = common.resolve_output_format(as_json=as_json, as_yaml=as_yaml)
    cred = common.require_login(require_write=True)
    bvid = common.extract_bvid_or_exit(bv_or_url)

    v = client.video.Video(bvid=bvid)
    info = client.run_or_exit(client._call_api("获取视频信息", v.get_info()), "获取视频信息失败")
    aid = info.get("aid")
    if not aid:
        common.console.print("[red]无法获取视频 aid[/red]")
        return

    action = 0 if undo else 1
    client.run_or_exit(
        client.like_comment(oid=aid, rpid=rpid, type_=1, action=action, credential=cred),
        "评论点赞失败",
    )

    payload = payloads.action_result("comment_like", bvid=bvid, rpid=rpid, undo=undo)

    def render() -> None:
        if undo:
            common.console.print(f"[yellow]👎 已取消评论点赞: rpid={rpid}[/yellow]")
        else:
            common.console.print(f"[green]👍 已点赞评论: rpid={rpid}[/green]")

    if common.emit_or_print(payload, output_format, render):
        return


@click.command()
@click.argument("bv_or_url")
@click.argument("rpid", type=int)
@common.structured_output_options
def comment_hate(bv_or_url: str, rpid: int, as_json: bool, as_yaml: bool):
    """点踩视频下的评论。

    用法: bili comment-hate BV1xxx 123456789
    """
    from .. import client

    output_format = common.resolve_output_format(as_json=as_json, as_yaml=as_yaml)
    cred = common.require_login(require_write=True)
    bvid = common.extract_bvid_or_exit(bv_or_url)

    v = client.video.Video(bvid=bvid)
    info = client.run_or_exit(client._call_api("获取视频信息", v.get_info()), "获取视频信息失败")
    aid = info.get("aid")
    if not aid:
        common.console.print("[red]无法获取视频 aid[/red]")
        return

    client.run_or_exit(
        client.hate_comment(oid=aid, rpid=rpid, type_=1, action=1, credential=cred),
        "评论点踩失败",
    )

    payload = payloads.action_result("comment_hate", bvid=bvid, rpid=rpid)

    def render() -> None:
        common.console.print(f"[green]👎 已点踩评论: rpid={rpid}[/green]")

    if common.emit_or_print(payload, output_format, render):
        return


@click.command()
@click.argument("bv_or_url")
@click.argument("rpid", type=int)
@common.structured_output_options
def comment_delete(bv_or_url: str, rpid: int, as_json: bool, as_yaml: bool):
    """删除视频下的评论（自己的评论或管理的评论区）。

    用法: bili comment-delete BV1xxx 123456789
    """
    from .. import client

    output_format = common.resolve_output_format(as_json=as_json, as_yaml=as_yaml)
    cred = common.require_login(require_write=True)
    bvid = common.extract_bvid_or_exit(bv_or_url)

    v = client.video.Video(bvid=bvid)
    info = client.run_or_exit(client._call_api("获取视频信息", v.get_info()), "获取视频信息失败")
    aid = info.get("aid")
    if not aid:
        common.console.print("[red]无法获取视频 aid[/red]")
        return

    client.run_or_exit(
        client.delete_comment(oid=aid, rpid=rpid, type_=1, credential=cred),
        "删除评论失败",
    )

    payload = payloads.action_result("comment_delete", bvid=bvid, rpid=rpid)

    def render() -> None:
        common.console.print(f"[green]🗑️ 已删除评论: rpid={rpid}[/green]")

    if common.emit_or_print(payload, output_format, render):
        return


@click.command()
@click.argument("bv_or_url")
@click.argument("rpid", type=int)
@click.option("--undo", is_flag=True, help="取消置顶。")
@common.structured_output_options
def comment_top(bv_or_url: str, rpid: int, undo: bool, as_json: bool, as_yaml: bool):
    """置顶或取消置顶视频下的评论（仅限一级评论）。

    用法: bili comment-top BV1xxx 123456789
    """
    from .. import client

    output_format = common.resolve_output_format(as_json=as_json, as_yaml=as_yaml)
    cred = common.require_login(require_write=True)
    bvid = common.extract_bvid_or_exit(bv_or_url)

    v = client.video.Video(bvid=bvid)
    info = client.run_or_exit(client._call_api("获取视频信息", v.get_info()), "获取视频信息失败")
    aid = info.get("aid")
    if not aid:
        common.console.print("[red]无法获取视频 aid[/red]")
        return

    action = 0 if undo else 1
    client.run_or_exit(
        client.top_comment(oid=aid, rpid=rpid, type_=1, action=action, credential=cred),
        "置顶评论失败",
    )

    payload = payloads.action_result("comment_top", bvid=bvid, rpid=rpid, undo=undo)

    def render() -> None:
        if undo:
            common.console.print(f"[yellow]📌 已取消置顶: rpid={rpid}[/yellow]")
        else:
            common.console.print(f"[green]📌 已置顶评论: rpid={rpid}[/green]")

    if common.emit_or_print(payload, output_format, render):
        return
