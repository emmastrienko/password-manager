import { onBeforeUnmount, ref, watch, type Ref } from 'vue'

/**
 * Turns a Blob (e.g. an image fetched with the access token) into an object URL for
 * <img src>, revoking the previous URL whenever the blob changes or the owner unmounts.
 */
export function useBlobUrl(blob: () => Blob | null | undefined): Ref<string | null> {
  const url = ref<string | null>(null)

  const revoke = (): void => {
    if (url.value) URL.revokeObjectURL(url.value)
  }

  watch(
    blob,
    (value) => {
      revoke()
      url.value = value ? URL.createObjectURL(value) : null
    },
    { immediate: true },
  )

  onBeforeUnmount(revoke)

  return url
}
