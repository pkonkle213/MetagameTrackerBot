import timedposts.automated_paid_users as paid_users


async def UpdatePaidAccess(tier: object) -> None:
    """Refresh paid access records for the subscribed tier."""
    if tier == "store":
        await paid_users.UpdatePaidStores()
    elif tier == "player":
        await paid_users.UpdatePaidUsers()
