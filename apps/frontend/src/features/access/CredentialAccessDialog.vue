<script setup lang="ts">
import { ArrowLeft, UserPlus } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import type { Credential, CredentialGrantee } from '@/api/types'
import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseConfirmDialog from '@/components/BaseConfirmDialog.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseSearchInput from '@/components/BaseSearchInput.vue'
import { useDebouncedModel } from '@/composables/useDebouncedModel'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import { accessApi } from '@/features/access/api'
import { useAccessCache } from '@/features/access/queries'
import { useCredentialGranteesQuery } from '@/features/credentials/queries'
import { useUserListQuery } from '@/features/users/queries'
import { formatDateTime } from '@/utils/format'

/**
 * ТЗ 4.4 "Користувачі з доступом": who can see one password, since when and how, with
 * "Забрати доступ" for each and "Додати користувача" to grant it to someone else.
 */
const { credential } = defineProps<{ credential: Credential }>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()
const toast = useToastStore()
const errorMessage = useErrorMessage()
const refresh = useAccessCache()

const grantees = useCredentialGranteesQuery(() => credential.id, open)
const adding = ref(false)
const search = ref('')

watch(open, (isOpen) => {
  if (isOpen) {
    adding.value = false
    search.value = ''
  }
})

// ---- The list: filtered as you type, on the client (it is one password's people) ----
const shown = computed(() => {
  const needle = search.value.trim().toLowerCase()
  const all = grantees.data.value ?? []
  if (!needle) return all
  return all.filter((g) =>
    [g.user.full_name, g.user.login, g.via_client?.full_name ?? ''].some((text) =>
      text.toLowerCase().includes(needle),
    ),
  )
})

const busy = ref<string | null>(null)

/** Runs a change for one person; `action` returns the message to show. */
async function run(userId: string, action: () => Promise<string>): Promise<void> {
  busy.value = userId
  try {
    toast.success(await action())
    refresh()
  } catch (error) {
    toast.error(errorMessage(error))
  } finally {
    busy.value = null
  }
}

// ---- Revoke: a direct grant goes at once; access through the client asks first ----
const clientRevoke = ref<CredentialGrantee | null>(null)
const clientRevokeOpen = computed({
  get: () => clientRevoke.value !== null,
  set: (value: boolean) => {
    if (!value) clientRevoke.value = null
  },
})

function revoke(grantee: CredentialGrantee): void {
  if (!grantee.direct) {
    clientRevoke.value = grantee
    return
  }
  void run(grantee.user.id, async () => {
    const result = await accessApi.revokeCredential(grantee.user.id, credential.id)
    // Granted both ways: the client grant still shows the password.
    return result.still_accessible ? t('access.toast.revokedStillVisible') : t('access.toast.revoked')
  })
}

async function revokeClient(): Promise<void> {
  const grantee = clientRevoke.value
  if (!grantee?.via_client) return
  const clientId = grantee.via_client.id
  await run(grantee.user.id, async () => {
    await accessApi.revokeClient(grantee.user.id, clientId)
    return t('access.toast.revoked')
  })
  clientRevoke.value = null
}

// ---- Add: pick active employees; one click grants the password ----
const userSearch = ref('')
const userSearchModel = useDebouncedModel(
  () => userSearch.value,
  (value) => (userSearch.value = value),
)
const candidates = useUserListQuery(() => ({
  q: userSearch.value.trim() || undefined,
  status: 'active',
  role: 'user',
  limit: 50,
  offset: 0,
}))
const grantedIds = computed(() => new Set((grantees.data.value ?? []).map((g) => g.user.id)))

function grant(userId: string, name: string): void {
  void run(userId, async () => {
    await accessApi.grant(userId, { credential_ids: [credential.id], client_ids: [] })
    return t('credentials.access.granted', { name })
  })
}

function viaText(grantee: CredentialGrantee): string {
  if (grantee.direct && grantee.via_client) {
    return t('credentials.access.both', { name: grantee.via_client.full_name })
  }
  return grantee.via_client ? t('access.viaClient', { name: grantee.via_client.full_name }) : t('access.direct')
}
</script>

<template>
  <BaseDialog
    v-model:open="open"
    wide
    :title="adding ? t('credentials.access.addTitle') : t('credentials.access.title')"
    :description="`${credential.source.name} · ${credential.login}`"
  >
    <template v-if="!adding">
      <div class="credential-access__toolbar">
        <BaseSearchInput
          v-model="search"
          :label="t('common.search')"
          :placeholder="t('credentials.access.search')"
        />
        <BaseButton @click="adding = true">
          <UserPlus
            :size="16"
            aria-hidden="true"
          />
          {{ t('credentials.access.add') }}
        </BaseButton>
      </div>

      <p
        v-if="grantees.isPending.value"
        class="credential-access__muted"
      >
        {{ t('common.loading') }}
      </p>
      <p
        v-else-if="!shown.length"
        class="credential-access__muted"
      >
        {{ search.trim() ? t('common.nothingFound') : t('credentials.access.empty') }}
      </p>
      <ul
        v-else
        class="credential-access__list"
      >
        <li
          v-for="grantee in shown"
          :key="grantee.user.id"
          class="credential-access__item"
        >
          <span class="credential-access__who">
            <span class="credential-access__name">{{ grantee.user.full_name }}</span>
            <span class="credential-access__muted">
              {{ t('credentials.access.since', { date: formatDateTime(grantee.granted_at) }) }}
            </span>
          </span>
          <BaseBadge :tone="grantee.direct ? 'blue' : 'purple'">
            {{ viaText(grantee) }}
          </BaseBadge>
          <BaseButton
            variant="ghost"
            size="small"
            :disabled="busy === grantee.user.id"
            @click="revoke(grantee)"
          >
            {{ t('access.revoke') }}
          </BaseButton>
        </li>
      </ul>
    </template>

    <template v-else>
      <div class="credential-access__toolbar">
        <BaseButton
          variant="ghost"
          size="small"
          @click="adding = false"
        >
          <ArrowLeft
            :size="14"
            aria-hidden="true"
          />
          {{ t('credentials.access.back') }}
        </BaseButton>
        <BaseSearchInput
          v-model="userSearchModel"
          :label="t('common.search')"
          :placeholder="t('users.searchPlaceholder')"
        />
      </div>
      <ul class="credential-access__list">
        <li
          v-for="user in candidates.data.value?.items ?? []"
          :key="user.id"
          class="credential-access__item"
        >
          <span class="credential-access__who">
            <span class="credential-access__name">{{ user.full_name }}</span>
            <span class="credential-access__muted">{{ user.login }}</span>
          </span>
          <span
            v-if="grantedIds.has(user.id)"
            class="credential-access__muted"
          >{{ t('access.grant.alreadyGranted') }}</span>
          <BaseButton
            v-else
            variant="outline"
            size="small"
            :disabled="busy === user.id"
            @click="grant(user.id, user.full_name)"
          >
            {{ t('credentials.access.grant') }}
          </BaseButton>
        </li>
        <li
          v-if="candidates.data.value && !candidates.data.value.items.length"
          class="credential-access__muted"
        >
          {{ t('common.nothingFound') }}
        </li>
      </ul>
    </template>

    <BaseConfirmDialog
      v-model:open="clientRevokeOpen"
      :title="t('access.confirmRevoke.title')"
      :text="
        t('credentials.access.revokeClient', {
          name: clientRevoke?.user.full_name ?? '',
          client: clientRevoke?.via_client?.full_name ?? '',
        })
      "
      :confirm-label="t('access.revoke')"
      danger
      :pending="busy !== null"
      @confirm="revokeClient"
    />
  </BaseDialog>
</template>

<style scoped>
.credential-access__toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}

.credential-access__toolbar > :deep(:not(button)) {
  flex: 1 1 220px;
}

.credential-access__list {
  display: flex;
  flex-direction: column;
  max-height: 420px;
  margin: 0;
  padding: 0;
  overflow-y: auto;
  list-style: none;
}

.credential-access__item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: 56px;
  padding: var(--space-2) 0;
  border-top: 1px solid var(--color-divider);
}

.credential-access__who {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
}

.credential-access__name {
  font-weight: 600;
}

.credential-access__muted {
  margin: 0;
  color: var(--color-text-muted);
  font-size: var(--text-small);
}
</style>
