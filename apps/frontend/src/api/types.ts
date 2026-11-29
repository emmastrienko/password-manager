import type { components } from '@/api/schema'

type Schemas = components['schemas']

export type AuthResponse = Schemas['AuthResponse']
export type User = Schemas['UserRead']
export type UserCreate = Schemas['UserCreate']
export type UserUpdate = Schemas['UserUpdate']
export type UserCreated = Schemas['UserCreated']
export type UserRole = User['role']
export type UserStatus = User['status']
export type TemporaryPassword = Schemas['TemporaryPassword']
/** A users-list row: the user plus how many clients, sources and passwords they can see. */
export type UserListItem = Schemas['UserListItem']
export type UserPage = Schemas['Page_UserListItem_']
export type UserRef = Schemas['UserRef']

export type PasswordPolicy = Schemas['PasswordPolicy']

export type Source = Schemas['SourceRead']
export type SourceCreate = Schemas['SourceCreate']
export type SourceUpdate = Schemas['SourceUpdate']
export type SourcePage = Schemas['SourcePage']

export type Credential = Schemas['CredentialRead']
export type CredentialCreate = Schemas['CredentialCreate']
export type CredentialUpdate = Schemas['CredentialUpdate']
export type CredentialSecrets = Schemas['CredentialSecrets']
export type CredentialPage = Schemas['Page_CredentialRead_']
/** A source's password with how many people can see it. */
export type SourceCredential = Schemas['SourceCredentialRead']
export type SourceCredentialPage = Schemas['SourceCredentialPage']
export type CredentialGrantee = Schemas['CredentialGrantee']
export type SourceRef = Schemas['SourceRef']

export type Client = Schemas['ClientRead']
export type ClientRef = Schemas['ClientRef']
export type ClientCreate = Schemas['ClientCreate']
export type ClientUpdate = Schemas['ClientUpdate']
export type ClientPage = Schemas['ClientPage']
export type ClientGrantee = Schemas['ClientGrantee']

export type UserAccess = Schemas['UserAccess']
export type AccessibleCredential = Schemas['AccessibleCredential']
export type ClientGrant = Schemas['ClientGrant']
export type AccessGrant = Schemas['AccessGrant']
export type GrantResult = Schemas['GrantResult']
export type RevokeResult = Schemas['RevokeResult']
export type MyCredentialPage = Schemas['MyCredentialPage']

export type RotationJob = Schemas['RotationJobRead']
export type RotationJobDetail = Schemas['RotationJobDetail']
export type RotationJobPage = Schemas['Page_RotationJobRead_']
export type RotationTask = Schemas['RotationTaskRead']
export type TaskExposure = Schemas['TaskExposure']
/** Why a password is decrypted; the audit log keeps it ("бачив" vs "скопіював"). */
export type RevealPurpose = Schemas['RevealPurpose']
export type RotationTaskPage = Schemas['TaskPage']
export type RotationTrigger = RotationJob['trigger']
export type RotationJobStatus = RotationJob['status']
export type RotationTaskStatus = RotationTask['status']
export type OffboardPreview = Schemas['OffboardPreview']
