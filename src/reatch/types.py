# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""The typed dicts of the API: responses, request params and webhook events (wire field names)."""

from __future__ import annotations

from reatch._generated.types import (
    AddSuppressionsBody as AddSuppressionsBody,
)
from reatch._generated.types import (
    ApiKey as ApiKey,
)
from reatch._generated.types import (
    ApiKeyCreated as ApiKeyCreated,
)
from reatch._generated.types import (
    ApiKeyDeleted as ApiKeyDeleted,
)
from reatch._generated.types import (
    ApiKeyList as ApiKeyList,
)
from reatch._generated.types import (
    ApiKeysCreateParams as ApiKeysCreateParams,
)
from reatch._generated.types import (
    ApiKeysListParams as ApiKeysListParams,
)
from reatch._generated.types import (
    ApiKeysUpdateParams as ApiKeysUpdateParams,
)
from reatch._generated.types import (
    Attachment as Attachment,
)
from reatch._generated.types import (
    AttachmentInput as AttachmentInput,
)
from reatch._generated.types import (
    AttachmentList as AttachmentList,
)
from reatch._generated.types import (
    AttachmentMeta as AttachmentMeta,
)
from reatch._generated.types import (
    BatchCreated as BatchCreated,
)
from reatch._generated.types import (
    BatchEmail as BatchEmail,
)
from reatch._generated.types import (
    BatchEmailPrivacy as BatchEmailPrivacy,
)
from reatch._generated.types import (
    BatchItemCreated as BatchItemCreated,
)
from reatch._generated.types import (
    BatchItemError as BatchItemError,
)
from reatch._generated.types import (
    BatchItemErrorError as BatchItemErrorError,
)
from reatch._generated.types import (
    BatchSendParams as BatchSendParams,
)
from reatch._generated.types import (
    CloudflareSetupBody as CloudflareSetupBody,
)
from reatch._generated.types import (
    CreateApiKeyBody as CreateApiKeyBody,
)
from reatch._generated.types import (
    CreateDomainBody as CreateDomainBody,
)
from reatch._generated.types import (
    CreateErasureBody as CreateErasureBody,
)
from reatch._generated.types import (
    CreateExportBody as CreateExportBody,
)
from reatch._generated.types import (
    CreateObjectionBody as CreateObjectionBody,
)
from reatch._generated.types import (
    CreateRestrictionBody as CreateRestrictionBody,
)
from reatch._generated.types import (
    CreateWebhookBody as CreateWebhookBody,
)
from reatch._generated.types import (
    DnsSetup as DnsSetup,
)
from reatch._generated.types import (
    DnsSetupRecordsItem as DnsSetupRecordsItem,
)
from reatch._generated.types import (
    Domain as Domain,
)
from reatch._generated.types import (
    DomainCapabilities as DomainCapabilities,
)
from reatch._generated.types import (
    DomainCapabilitiesSettings as DomainCapabilitiesSettings,
)
from reatch._generated.types import (
    DomainDeleted as DomainDeleted,
)
from reatch._generated.types import (
    DomainList as DomainList,
)
from reatch._generated.types import (
    DomainRecordsItem as DomainRecordsItem,
)
from reatch._generated.types import (
    DomainsCreateParams as DomainsCreateParams,
)
from reatch._generated.types import (
    DomainsDnsSetupCloudflareParams as DomainsDnsSetupCloudflareParams,
)
from reatch._generated.types import (
    DomainsListParams as DomainsListParams,
)
from reatch._generated.types import (
    DomainsUpdateParams as DomainsUpdateParams,
)
from reatch._generated.types import (
    DomainTracking as DomainTracking,
)
from reatch._generated.types import (
    DomainTrackingSettings as DomainTrackingSettings,
)
from reatch._generated.types import (
    DomainVerifyAccepted as DomainVerifyAccepted,
)
from reatch._generated.types import (
    Email as Email,
)
from reatch._generated.types import (
    EmailCreated as EmailCreated,
)
from reatch._generated.types import (
    EmailEvent as EmailEvent,
)
from reatch._generated.types import (
    EmailEventDetail as EmailEventDetail,
)
from reatch._generated.types import (
    EmailEventList as EmailEventList,
)
from reatch._generated.types import (
    EmailList as EmailList,
)
from reatch._generated.types import (
    EmailRecipient as EmailRecipient,
)
from reatch._generated.types import (
    EmailRecipientList as EmailRecipientList,
)
from reatch._generated.types import (
    EmailRecipientsItem as EmailRecipientsItem,
)
from reatch._generated.types import (
    EmailsEventsListParams as EmailsEventsListParams,
)
from reatch._generated.types import (
    EmailsListParams as EmailsListParams,
)
from reatch._generated.types import (
    EmailsRecipientsListParams as EmailsRecipientsListParams,
)
from reatch._generated.types import (
    EmailsSearchParams as EmailsSearchParams,
)
from reatch._generated.types import (
    EmailsSendParams as EmailsSendParams,
)
from reatch._generated.types import (
    EmailSummary as EmailSummary,
)
from reatch._generated.types import (
    EmailsUpdateParams as EmailsUpdateParams,
)
from reatch._generated.types import (
    ErasureReceipt as ErasureReceipt,
)
from reatch._generated.types import (
    ErasureReceiptDeleted as ErasureReceiptDeleted,
)
from reatch._generated.types import (
    ErasureReceiptPendingInFlight as ErasureReceiptPendingInFlight,
)
from reatch._generated.types import (
    ErasureReceiptResidualItem as ErasureReceiptResidualItem,
)
from reatch._generated.types import (
    ErasureReceiptRetainedItem as ErasureReceiptRetainedItem,
)
from reatch._generated.types import (
    LookupSuppressionBody as LookupSuppressionBody,
)
from reatch._generated.types import (
    PrivacyErasure as PrivacyErasure,
)
from reatch._generated.types import (
    PrivacyErasuresCreateParams as PrivacyErasuresCreateParams,
)
from reatch._generated.types import (
    PrivacyExport as PrivacyExport,
)
from reatch._generated.types import (
    PrivacyExportsCreateParams as PrivacyExportsCreateParams,
)
from reatch._generated.types import (
    PrivacyObjection as PrivacyObjection,
)
from reatch._generated.types import (
    PrivacyObjectionsCreateParams as PrivacyObjectionsCreateParams,
)
from reatch._generated.types import (
    PrivacyPurgesListParams as PrivacyPurgesListParams,
)
from reatch._generated.types import (
    PrivacyRequest as PrivacyRequest,
)
from reatch._generated.types import (
    PrivacyRequestList as PrivacyRequestList,
)
from reatch._generated.types import (
    PrivacyRequestsListParams as PrivacyRequestsListParams,
)
from reatch._generated.types import (
    PrivacyRestrictionsCreateParams as PrivacyRestrictionsCreateParams,
)
from reatch._generated.types import (
    PrivacyRetentionUpdateParams as PrivacyRetentionUpdateParams,
)
from reatch._generated.types import (
    PrivacySubjectsSearchParams as PrivacySubjectsSearchParams,
)
from reatch._generated.types import (
    PurgeRecord as PurgeRecord,
)
from reatch._generated.types import (
    PurgeRecordList as PurgeRecordList,
)
from reatch._generated.types import (
    RecipientCounts as RecipientCounts,
)
from reatch._generated.types import (
    RemoveSuppressionsBody as RemoveSuppressionsBody,
)
from reatch._generated.types import (
    RescheduleEmailBody as RescheduleEmailBody,
)
from reatch._generated.types import (
    Restriction as Restriction,
)
from reatch._generated.types import (
    RetentionPolicy as RetentionPolicy,
)
from reatch._generated.types import (
    RetentionPolicyFixed as RetentionPolicyFixed,
)
from reatch._generated.types import (
    SearchEmailsBody as SearchEmailsBody,
)
from reatch._generated.types import (
    SendBatchBody as SendBatchBody,
)
from reatch._generated.types import (
    SendEmailBody as SendEmailBody,
)
from reatch._generated.types import (
    SendEmailBodyPrivacy as SendEmailBodyPrivacy,
)
from reatch._generated.types import (
    SubjectSearch as SubjectSearch,
)
from reatch._generated.types import (
    SubjectSearchBody as SubjectSearchBody,
)
from reatch._generated.types import (
    SubjectSearchCounts as SubjectSearchCounts,
)
from reatch._generated.types import (
    SubjectSearchRestriction as SubjectSearchRestriction,
)
from reatch._generated.types import (
    SubjectSearchSuppression as SubjectSearchSuppression,
)
from reatch._generated.types import (
    Suppression as Suppression,
)
from reatch._generated.types import (
    SuppressionAdded as SuppressionAdded,
)
from reatch._generated.types import (
    SuppressionDeleted as SuppressionDeleted,
)
from reatch._generated.types import (
    SuppressionList as SuppressionList,
)
from reatch._generated.types import (
    SuppressionsAddParams as SuppressionsAddParams,
)
from reatch._generated.types import (
    SuppressionsListParams as SuppressionsListParams,
)
from reatch._generated.types import (
    SuppressionsLookupParams as SuppressionsLookupParams,
)
from reatch._generated.types import (
    SuppressionsRemoved as SuppressionsRemoved,
)
from reatch._generated.types import (
    SuppressionsRemoveParams as SuppressionsRemoveParams,
)
from reatch._generated.types import (
    UnknownWebhookEvent as UnknownWebhookEvent,
)
from reatch._generated.types import (
    UpdateApiKeyBody as UpdateApiKeyBody,
)
from reatch._generated.types import (
    UpdateDomainBody as UpdateDomainBody,
)
from reatch._generated.types import (
    UpdateRetentionBody as UpdateRetentionBody,
)
from reatch._generated.types import (
    UpdateWebhookBody as UpdateWebhookBody,
)
from reatch._generated.types import (
    Usage as Usage,
)
from reatch._generated.types import (
    UsageDaily as UsageDaily,
)
from reatch._generated.types import (
    UsageDaysItem as UsageDaysItem,
)
from reatch._generated.types import (
    UsageMonthly as UsageMonthly,
)
from reatch._generated.types import (
    UsageOverage as UsageOverage,
)
from reatch._generated.types import (
    UsagePendingChange as UsagePendingChange,
)
from reatch._generated.types import (
    UsagePeriod as UsagePeriod,
)
from reatch._generated.types import (
    UsagePlan as UsagePlan,
)
from reatch._generated.types import (
    Webhook as Webhook,
)
from reatch._generated.types import (
    WebhookAttempt as WebhookAttempt,
)
from reatch._generated.types import (
    WebhookAttemptList as WebhookAttemptList,
)
from reatch._generated.types import (
    WebhookCreated as WebhookCreated,
)
from reatch._generated.types import (
    WebhookDeleted as WebhookDeleted,
)
from reatch._generated.types import (
    WebhookDelivery as WebhookDelivery,
)
from reatch._generated.types import (
    WebhookDeliveryList as WebhookDeliveryList,
)
from reatch._generated.types import (
    WebhookEvent as WebhookEvent,
)
from reatch._generated.types import (
    WebhookEventAccountUsageThreshold as WebhookEventAccountUsageThreshold,
)
from reatch._generated.types import (
    WebhookEventAccountUsageThresholdData as WebhookEventAccountUsageThresholdData,
)
from reatch._generated.types import (
    WebhookEventDomainCreated as WebhookEventDomainCreated,
)
from reatch._generated.types import (
    WebhookEventDomainDeleted as WebhookEventDomainDeleted,
)
from reatch._generated.types import (
    WebhookEventDomainUpdated as WebhookEventDomainUpdated,
)
from reatch._generated.types import (
    WebhookEventEmailBounced as WebhookEventEmailBounced,
)
from reatch._generated.types import (
    WebhookEventEmailBouncedData as WebhookEventEmailBouncedData,
)
from reatch._generated.types import (
    WebhookEventEmailBouncedDataBounce as WebhookEventEmailBouncedDataBounce,
)
from reatch._generated.types import (
    WebhookEventEmailCanceled as WebhookEventEmailCanceled,
)
from reatch._generated.types import (
    WebhookEventEmailCanceledData as WebhookEventEmailCanceledData,
)
from reatch._generated.types import (
    WebhookEventEmailComplained as WebhookEventEmailComplained,
)
from reatch._generated.types import (
    WebhookEventEmailComplainedData as WebhookEventEmailComplainedData,
)
from reatch._generated.types import (
    WebhookEventEmailDelivered as WebhookEventEmailDelivered,
)
from reatch._generated.types import (
    WebhookEventEmailDeliveredData as WebhookEventEmailDeliveredData,
)
from reatch._generated.types import (
    WebhookEventEmailDeliveryDelayed as WebhookEventEmailDeliveryDelayed,
)
from reatch._generated.types import (
    WebhookEventEmailDeliveryDelayedData as WebhookEventEmailDeliveryDelayedData,
)
from reatch._generated.types import (
    WebhookEventEmailDeliveryDelayedDataDelay as WebhookEventEmailDeliveryDelayedDataDelay,
)
from reatch._generated.types import (
    WebhookEventEmailFailed as WebhookEventEmailFailed,
)
from reatch._generated.types import (
    WebhookEventEmailFailedData as WebhookEventEmailFailedData,
)
from reatch._generated.types import (
    WebhookEventEmailFailedDataFailure as WebhookEventEmailFailedDataFailure,
)
from reatch._generated.types import (
    WebhookEventEmailScheduled as WebhookEventEmailScheduled,
)
from reatch._generated.types import (
    WebhookEventEmailScheduledData as WebhookEventEmailScheduledData,
)
from reatch._generated.types import (
    WebhookEventEmailSent as WebhookEventEmailSent,
)
from reatch._generated.types import (
    WebhookEventEmailSentData as WebhookEventEmailSentData,
)
from reatch._generated.types import (
    WebhookEventEmailSuppressed as WebhookEventEmailSuppressed,
)
from reatch._generated.types import (
    WebhookEventEmailSuppressedData as WebhookEventEmailSuppressedData,
)
from reatch._generated.types import (
    WebhookEventEmailSuppressedDataSuppression as WebhookEventEmailSuppressedDataSuppression,
)
from reatch._generated.types import (
    WebhookEventPrivacyRequestCompleted as WebhookEventPrivacyRequestCompleted,
)
from reatch._generated.types import (
    WebhookEventPrivacyRequestCompletedData as WebhookEventPrivacyRequestCompletedData,
)
from reatch._generated.types import (
    WebhookEventSuppressionAdded as WebhookEventSuppressionAdded,
)
from reatch._generated.types import (
    WebhookEventSuppressionAddedData as WebhookEventSuppressionAddedData,
)
from reatch._generated.types import (
    WebhookEventSuppressionRemoved as WebhookEventSuppressionRemoved,
)
from reatch._generated.types import (
    WebhookEventSuppressionRemovedData as WebhookEventSuppressionRemovedData,
)
from reatch._generated.types import (
    WebhookEventWebhookTest as WebhookEventWebhookTest,
)
from reatch._generated.types import (
    WebhookEventWebhookTestData as WebhookEventWebhookTestData,
)
from reatch._generated.types import (
    WebhookList as WebhookList,
)
from reatch._generated.types import (
    WebhooksCreateParams as WebhooksCreateParams,
)
from reatch._generated.types import (
    WebhooksDeliveriesAttemptsListParams as WebhooksDeliveriesAttemptsListParams,
)
from reatch._generated.types import (
    WebhooksDeliveriesListParams as WebhooksDeliveriesListParams,
)
from reatch._generated.types import (
    WebhookSecretRotated as WebhookSecretRotated,
)
from reatch._generated.types import (
    WebhooksListParams as WebhooksListParams,
)
from reatch._generated.types import (
    WebhooksUpdateParams as WebhooksUpdateParams,
)

__all__ = [
    "AddSuppressionsBody",
    "ApiKey",
    "ApiKeyCreated",
    "ApiKeyDeleted",
    "ApiKeyList",
    "ApiKeysCreateParams",
    "ApiKeysListParams",
    "ApiKeysUpdateParams",
    "Attachment",
    "AttachmentInput",
    "AttachmentList",
    "AttachmentMeta",
    "BatchCreated",
    "BatchEmail",
    "BatchEmailPrivacy",
    "BatchItemCreated",
    "BatchItemError",
    "BatchItemErrorError",
    "BatchSendParams",
    "CloudflareSetupBody",
    "CreateApiKeyBody",
    "CreateDomainBody",
    "CreateErasureBody",
    "CreateExportBody",
    "CreateObjectionBody",
    "CreateRestrictionBody",
    "CreateWebhookBody",
    "DnsSetup",
    "DnsSetupRecordsItem",
    "Domain",
    "DomainCapabilities",
    "DomainCapabilitiesSettings",
    "DomainDeleted",
    "DomainList",
    "DomainRecordsItem",
    "DomainTracking",
    "DomainTrackingSettings",
    "DomainVerifyAccepted",
    "DomainsCreateParams",
    "DomainsDnsSetupCloudflareParams",
    "DomainsListParams",
    "DomainsUpdateParams",
    "Email",
    "EmailCreated",
    "EmailEvent",
    "EmailEventDetail",
    "EmailEventList",
    "EmailList",
    "EmailRecipient",
    "EmailRecipientList",
    "EmailRecipientsItem",
    "EmailSummary",
    "EmailsEventsListParams",
    "EmailsListParams",
    "EmailsRecipientsListParams",
    "EmailsSearchParams",
    "EmailsSendParams",
    "EmailsUpdateParams",
    "ErasureReceipt",
    "ErasureReceiptDeleted",
    "ErasureReceiptPendingInFlight",
    "ErasureReceiptResidualItem",
    "ErasureReceiptRetainedItem",
    "LookupSuppressionBody",
    "PrivacyErasure",
    "PrivacyErasuresCreateParams",
    "PrivacyExport",
    "PrivacyExportsCreateParams",
    "PrivacyObjection",
    "PrivacyObjectionsCreateParams",
    "PrivacyPurgesListParams",
    "PrivacyRequest",
    "PrivacyRequestList",
    "PrivacyRequestsListParams",
    "PrivacyRestrictionsCreateParams",
    "PrivacyRetentionUpdateParams",
    "PrivacySubjectsSearchParams",
    "PurgeRecord",
    "PurgeRecordList",
    "RecipientCounts",
    "RemoveSuppressionsBody",
    "RescheduleEmailBody",
    "Restriction",
    "RetentionPolicy",
    "RetentionPolicyFixed",
    "SearchEmailsBody",
    "SendBatchBody",
    "SendEmailBody",
    "SendEmailBodyPrivacy",
    "SubjectSearch",
    "SubjectSearchBody",
    "SubjectSearchCounts",
    "SubjectSearchRestriction",
    "SubjectSearchSuppression",
    "Suppression",
    "SuppressionAdded",
    "SuppressionDeleted",
    "SuppressionList",
    "SuppressionsAddParams",
    "SuppressionsListParams",
    "SuppressionsLookupParams",
    "SuppressionsRemoveParams",
    "SuppressionsRemoved",
    "UnknownWebhookEvent",
    "UpdateApiKeyBody",
    "UpdateDomainBody",
    "UpdateRetentionBody",
    "UpdateWebhookBody",
    "Usage",
    "UsageDaily",
    "UsageDaysItem",
    "UsageMonthly",
    "UsageOverage",
    "UsagePendingChange",
    "UsagePeriod",
    "UsagePlan",
    "Webhook",
    "WebhookAttempt",
    "WebhookAttemptList",
    "WebhookCreated",
    "WebhookDeleted",
    "WebhookDelivery",
    "WebhookDeliveryList",
    "WebhookEvent",
    "WebhookEventAccountUsageThreshold",
    "WebhookEventAccountUsageThresholdData",
    "WebhookEventDomainCreated",
    "WebhookEventDomainDeleted",
    "WebhookEventDomainUpdated",
    "WebhookEventEmailBounced",
    "WebhookEventEmailBouncedData",
    "WebhookEventEmailBouncedDataBounce",
    "WebhookEventEmailCanceled",
    "WebhookEventEmailCanceledData",
    "WebhookEventEmailComplained",
    "WebhookEventEmailComplainedData",
    "WebhookEventEmailDelivered",
    "WebhookEventEmailDeliveredData",
    "WebhookEventEmailDeliveryDelayed",
    "WebhookEventEmailDeliveryDelayedData",
    "WebhookEventEmailDeliveryDelayedDataDelay",
    "WebhookEventEmailFailed",
    "WebhookEventEmailFailedData",
    "WebhookEventEmailFailedDataFailure",
    "WebhookEventEmailScheduled",
    "WebhookEventEmailScheduledData",
    "WebhookEventEmailSent",
    "WebhookEventEmailSentData",
    "WebhookEventEmailSuppressed",
    "WebhookEventEmailSuppressedData",
    "WebhookEventEmailSuppressedDataSuppression",
    "WebhookEventPrivacyRequestCompleted",
    "WebhookEventPrivacyRequestCompletedData",
    "WebhookEventSuppressionAdded",
    "WebhookEventSuppressionAddedData",
    "WebhookEventSuppressionRemoved",
    "WebhookEventSuppressionRemovedData",
    "WebhookEventWebhookTest",
    "WebhookEventWebhookTestData",
    "WebhookList",
    "WebhookSecretRotated",
    "WebhooksCreateParams",
    "WebhooksDeliveriesAttemptsListParams",
    "WebhooksDeliveriesListParams",
    "WebhooksListParams",
    "WebhooksUpdateParams",
]
