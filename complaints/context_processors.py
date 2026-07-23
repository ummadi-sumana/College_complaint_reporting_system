def notifications_processor(request):
    if request.user.is_authenticated:
        unread_count = request.user.notifications.filter(is_read=False).count()
        unread_notifications = request.user.notifications.filter(is_read=False).order_by('-created_at')[:5]
        return {
            'unread_notifications_count': unread_count,
            'unread_notifications_list': unread_notifications,
        }
    return {
        'unread_notifications_count': 0,
        'unread_notifications_list': [],
    }
