import type { UserRole, UserStatus } from '@/api/types'
import type { BadgeTone } from '@/components/BaseBadge.vue'

export const USER_STATUSES: readonly UserStatus[] = ['active', 'blocked', 'offboarded']
export const USER_ROLES: readonly UserRole[] = ['user', 'admin']

export const STATUS_TONE: Record<UserStatus, BadgeTone> = {
  active: 'green',
  blocked: 'amber',
  offboarded: 'neutral',
}

export const ROLE_TONE: Record<UserRole, BadgeTone> = {
  admin: 'purple',
  user: 'blue',
}

export function isUserStatus(value: string): value is UserStatus {
  return (USER_STATUSES as readonly string[]).includes(value)
}
