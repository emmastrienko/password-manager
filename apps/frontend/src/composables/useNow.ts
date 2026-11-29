import { getCurrentScope, onScopeDispose, ref, type Ref } from 'vue'

const now = ref(new Date())
let timer: ReturnType<typeof setInterval> | undefined
let users = 0

/**
 * The current time, refreshed every minute and shared by all users, so relative dates
 * ("5 хв тому") stay true while a page is open, with one timer however many rows show them.
 */
export function useNow(): Readonly<Ref<Date>> {
  if (users++ === 0) {
    now.value = new Date()
    timer = setInterval(() => {
      now.value = new Date()
    }, 60_000)
  }
  if (getCurrentScope()) {
    onScopeDispose(() => {
      if (--users === 0) clearInterval(timer)
    })
  }
  return now
}
