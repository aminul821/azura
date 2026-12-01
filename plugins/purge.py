from telethon import events


def setup(client):

    # =========================
    # DELETE SINGLE MESSAGE
    # =========================
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.del$"))
    async def del_cmd(event):

        if not event.reply_to_msg_id:
            return await event.delete()

        reply = await event.get_reply_message()

        try:
            await reply.delete()
        except Exception:
            pass

        try:
            await event.delete()
        except Exception:
            pass

    # =========================
    # PURGE MESSAGES
    # =========================
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.purge$"))
    async def purge_cmd(event):

        if not event.reply_to_msg_id:
            return await event.delete()

        chat = event.chat_id
        reply = await event.get_reply_message()

        # collect messages to delete
        ids = []
        async for msg in client.iter_messages(
            chat,
            min_id=reply.id,
            max_id=event.id
        ):
            ids.append(msg.id)

        if ids:
            try:
                await client.delete_messages(chat, ids)
            except Exception:
                pass

        # delete command itself if still there
        try:
            await event.delete()
        except Exception:
            pass
