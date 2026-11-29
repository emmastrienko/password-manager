<script setup lang="ts">
import { Bold, Italic, Link, List, ListOrdered, Strikethrough, Unlink } from '@lucide/vue'
import StarterKit from '@tiptap/starter-kit'
import { EditorContent, useEditor } from '@tiptap/vue-3'
import { onBeforeUnmount, useId, watch } from 'vue'
import { useI18n } from 'vue-i18n'

/**
 * Minimal rich text: paragraphs, bold/italic/strike, lists and links. The toolbar only
 * offers what the server keeps; the server sanitizes the HTML again in any case.
 */
const { label, hint } = defineProps<{ label: string; hint?: string }>()

const html = defineModel<string>({ required: true })

const { t } = useI18n()
const id = useId()

const editor = useEditor({
  content: html.value,
  extensions: [
    StarterKit.configure({
      heading: false,
      codeBlock: false,
      horizontalRule: false,
      underline: false,
      link: {
        openOnClick: false,
        autolink: true,
        protocols: ['http', 'https', 'mailto'],
        HTMLAttributes: { rel: 'noopener noreferrer nofollow', target: null },
      },
    }),
  ],
  editorProps: {
    attributes: { class: 'base-rich-text-editor__content', 'aria-labelledby': id },
  },
  onUpdate: ({ editor: current }) => {
    html.value = current.isEmpty ? '' : current.getHTML()
  },
})

// Follow outside changes (e.g. the form being reset) without fighting the cursor.
watch(html, (value) => {
  const current = editor.value
  if (current && value !== (current.isEmpty ? '' : current.getHTML())) {
    current.commands.setContent(value, { emitUpdate: false })
  }
})

onBeforeUnmount(() => editor.value?.destroy())

function toggleLink(): void {
  const current = editor.value
  if (!current) return
  if (current.isActive('link')) {
    current.chain().focus().unsetLink().run()
    return
  }
  const href = window.prompt(t('editor.linkPrompt'), 'https://')?.trim()
  if (href && /^(https?:\/\/|mailto:)/i.test(href)) {
    current.chain().focus().extendMarkRange('link').setLink({ href }).run()
  }
}

const tools = [
  { key: 'bold', icon: Bold, run: () => editor.value?.chain().focus().toggleBold().run() },
  { key: 'italic', icon: Italic, run: () => editor.value?.chain().focus().toggleItalic().run() },
  { key: 'strike', icon: Strikethrough, run: () => editor.value?.chain().focus().toggleStrike().run() },
  { key: 'bulletList', icon: List, run: () => editor.value?.chain().focus().toggleBulletList().run() },
  {
    key: 'orderedList',
    icon: ListOrdered,
    run: () => editor.value?.chain().focus().toggleOrderedList().run(),
  },
] as const
</script>

<template>
  <div class="base-rich-text-editor">
    <span
      :id="id"
      class="base-rich-text-editor__label"
    >{{ label }}</span>
    <div class="base-rich-text-editor__frame">
      <div
        class="base-rich-text-editor__toolbar"
        role="toolbar"
        :aria-label="t('editor.label')"
      >
        <button
          v-for="tool in tools"
          :key="tool.key"
          type="button"
          class="base-rich-text-editor__tool"
          :class="{ 'base-rich-text-editor__tool--active': editor?.isActive(tool.key) }"
          :aria-label="t(`editor.${tool.key}`)"
          :title="t(`editor.${tool.key}`)"
          :aria-pressed="editor?.isActive(tool.key) ?? false"
          @click="tool.run"
        >
          <component
            :is="tool.icon"
            :size="16"
            aria-hidden="true"
          />
        </button>
        <button
          type="button"
          class="base-rich-text-editor__tool"
          :class="{ 'base-rich-text-editor__tool--active': editor?.isActive('link') }"
          :aria-label="editor?.isActive('link') ? t('editor.unlink') : t('editor.link')"
          :title="editor?.isActive('link') ? t('editor.unlink') : t('editor.link')"
          @click="toggleLink"
        >
          <component
            :is="editor?.isActive('link') ? Unlink : Link"
            :size="16"
            aria-hidden="true"
          />
        </button>
      </div>
      <EditorContent :editor="editor" />
    </div>
    <p
      v-if="hint"
      class="base-rich-text-editor__hint"
    >
      {{ hint }}
    </p>
  </div>
</template>

<style scoped>
.base-rich-text-editor {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.base-rich-text-editor__label {
  font-size: var(--text-secondary);
  color: var(--color-text-muted);
}

.base-rich-text-editor__frame {
  overflow: hidden;
  border-radius: var(--radius-icon-button);
  background: var(--color-panel);
}

.base-rich-text-editor__frame:focus-within {
  outline: var(--focus-ring-input);
  background: var(--color-card);
}

.base-rich-text-editor__toolbar {
  display: flex;
  gap: var(--space-1);
  padding: var(--space-1);
  border-bottom: 1px solid var(--color-divider);
}

.base-rich-text-editor__tool {
  display: inline-grid;
  place-items: center;
  width: var(--icon-button-size);
  height: var(--icon-button-size);
  border: 0;
  border-radius: var(--radius-icon-button);
  background: transparent;
  color: var(--color-text-muted);
  cursor: pointer;
}

.base-rich-text-editor__tool--active {
  background: var(--color-card);
  color: var(--color-text);
}

.base-rich-text-editor :deep(.base-rich-text-editor__content) {
  min-height: 96px;
  max-height: 240px;
  overflow-y: auto;
  padding: var(--space-3) var(--space-4);
  outline: none;
}

.base-rich-text-editor :deep(.base-rich-text-editor__content p) {
  margin: 0 0 var(--space-2);
}

.base-rich-text-editor__hint {
  margin: 0;
  padding: 0 var(--space-4);
  font-size: var(--text-small);
  color: var(--color-text-muted);
}
</style>
