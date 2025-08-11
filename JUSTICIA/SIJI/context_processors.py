from SIJI.models import Notification

def notifications_context(request):
    if request.user.is_authenticated:
        notif_count = Notification.objects.filter(destinataire=request.user, lue=False).count()
        notifications_non_lues = Notification.objects.filter(destinataire=request.user, lue=False).order_by('-date_creation')[:10]
    else:
        notif_count = 0
        notifications_non_lues = []
    return {
        'notif_count': notif_count,
        'notifications_non_lues': notifications_non_lues,
    } 