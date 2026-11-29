import type { RotationJobStatus, RotationTaskStatus } from '@/api/types'
import type { BadgeTone } from '@/components/BaseBadge.vue'

export const TASK_TONE: Record<RotationTaskStatus, BadgeTone> = {
  manual_required: 'amber',
  done: 'green',
  cancelled: 'neutral',
}

export const JOB_TONE: Record<RotationJobStatus, BadgeTone> = {
  running: 'blue',
  needs_attention: 'amber',
  done: 'green',
}
