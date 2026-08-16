import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Bell } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { formatDateShort, cn } from '@/utils'

interface Notification {
  id: string; type: string; title: string; message: string
  is_read: boolean; created_at: string
}

export default function AccountNotifications() {
  const qc = useQueryClient()
  const { data, isLoading } = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => { const { data } = await apiClient.get('/api/v1/notifications'); return data.data },
  })
  const notifications: Notification[] = data?.items ?? []

  const markRead = useMutation({
    mutationFn: (id: string) => apiClient.patch(`/api/v1/notifications/${id}/read`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  })

  const markAllRead = useMutation({
    mutationFn: () => apiClient.post('/api/v1/notifications/read-all'),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  })

  const unread = notifications.filter(n => !n.is_read).length

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="font-serif text-2xl font-semibold text-brand-950">
          Notifications {unread > 0 && <span className="text-brand-400 text-lg font-normal">({unread})</span>}
        </h1>
        {unread > 0 && (
          <button onClick={() => markAllRead.mutate()} className="text-xs text-brand-500 hover:text-brand-950 underline">
            Mark all read
          </button>
        )}
      </div>

      {isLoading ? (
        <div className="space-y-2">{[1,2,3].map(i => <div key={i} className="h-16 bg-brand-50 animate-pulse" />)}</div>
      ) : notifications.length === 0 ? (
        <div className="border border-brand-100 p-10 text-center">
          <Bell className="w-8 h-8 text-brand-200 mx-auto mb-3" />
          <p className="text-brand-400 text-sm">No notifications yet</p>
        </div>
      ) : (
        <div className="space-y-2">
          {notifications.map(n => (
            <div
              key={n.id}
              className={cn('border p-4 cursor-pointer transition-colors', n.is_read ? 'border-brand-100' : 'border-brand-300 bg-brand-50')}
              onClick={() => !n.is_read && markRead.mutate(n.id)}
            >
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className={cn('text-sm', !n.is_read ? 'font-semibold text-brand-950' : 'font-medium text-brand-700')}>{n.title}</p>
                  <p className="text-xs text-brand-500 mt-0.5">{n.message}</p>
                </div>
                <span className="text-xs text-brand-400 shrink-0">{formatDateShort(n.created_at)}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
