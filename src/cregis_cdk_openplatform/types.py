"""Typed request / response definitions aligned with the OpenAPI contract.

Field names use the wire JSON naming (camelCase) because these TypedDicts are
plain ``dict`` objects at runtime that are serialized directly to the gateway.
Request types split required fields (base TypedDict) from optional fields
(``total=False`` subclass). Response types are ``total=False`` because the
gateway may omit fields across environments.
"""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Mapping, Optional, TypedDict, Union

# ============ Core Types ============


class ApiResponse(TypedDict, total=False):
    code: int
    message: str
    data: Any
    traceId: str


class OrderItem(TypedDict):
    column: str
    asc: bool


class PaginatedResponse(TypedDict, total=False):
    records: List[Any]
    total: int
    current: int
    size: int
    pages: int
    orders: List[OrderItem]


# ============ Signature Types ============


class BasicInfo(TypedDict):
    appId: str
    timestamp: int
    nonce: str
    signature: str


class BasicInfoWithAuthorization(BasicInfo):
    authorizationId: str


# ============ Enumerations ============

BusinessScope = Literal["DEDICATED_ACCOUNT", "OMNIBUS_ACCOUNT", "OPEN_API_PROXY"]
Topology = Literal["ORBIT", "SINGLE_GENERAL", "QUAD_SMART_ISOLATION"]
AccountType = Literal[
    "FREEZE",
    "DEPOSIT",
    "PRIMARY",
    "RECEIVABLE",
    "PAYOUT",
    "PAYIN",
    "GENERAL_GAS",
    "QUARANTINE",
    "DIRTY",
]
VaultAccountType = Literal[
    "GENERAL_ACQUIRING", "SMART_ACQUIRING", "SMART", "GENERAL", "GMA", "TMA"
]
CreationType = Literal["PLATFORM", "THIRD_PARTY"]
TreasuryUnitStatus = Literal["ACTIVATED", "FROZEN", "CLOSED", "PENDING"]
AddressStatus = Literal[1, 2, 3, 4]
AddressSeries = Literal[
    "EVM", "BTC", "TRON", "BRC20", "SOL", "POLKA", "SUI", "COSMOS", "TON"
]
RiskLevel = Literal["LOW", "MEDIUM", "HIGH"]
PayoutOperation = Literal["withdraw", "allocate", "payout"]
MerchantType = Literal["NON_FINANCIAL_CORPORATE", "REGULATED_VASP", "INTERNAL_SYSTEM"]
LangCode = Literal[
    "zh_CN",
    "zh_TW",
    "en_US",
    "en_GB",
    "ja_JP",
    "ko_KR",
    "fr_FR",
    "de_DE",
    "es_ES",
    "it_IT",
    "ru_RU",
    "pt_PT",
    "pt_BR",
    "vi_VN",
    "th_TH",
    "id_ID",
    "tr_TR",
    "ar_SA",
    "he_IL",
    "nl_NL",
    "pl_PL",
    "sv_SE",
    "fi_FI",
    "da_DK",
    "no_NO",
    "cs_CZ",
    "hu_HU",
    "ro_RO",
    "el_GR",
    "ms_MY",
    "uk_UA",
]
AuditTaskStatus = Literal[
    "AUDITING",
    "REJECTED",
    "AUDIT_REJECTED",
    "AUDIT_PASSED",
    "SIGNING",
    "SIGN_FAILED",
    "SIGN_SUCCEED",
    "FAILED",
    "WAITING",
    "SIGN_REJECTED",
    "ALL_BROADCAST_SUCCEED",
    "PARTIALLY_BROADCAST_SUCCEED",
    "ALL_BROADCAST_FAILED",
    "BROADCAST_FAILED",
    "BROADCAST_EXCEPTION",
    "EXPIRED",
]
AlgoType = Literal["ECDSA", "EC_SCHNORR", "ED_DSA", "UNASSIGNED", "ED25519"]
TaskOperation = Literal[
    "DEPLOY_SMART_CONTRACT",
    "PAYOUT",
    "WITHDRAW",
    "ALLOCATE",
    "SET_WHITE_LIST",
    "BOARD",
    "FUND_FLOW",
]
ActivityDirection = Literal["IN", "OUT"]
ActivityStatus = Literal[
    "SUBMITTING",
    "APPROVED",
    "REJECTED",
    "FAILED",
    "BROADCAST_SUCCESS",
    "CONFIRMING",
    "COMPLETED",
    "EXPIRED",
    "PENDING_CONFIRMATION",
    "PENDING_COMPLIANCE",
    "PENDING_REVIEW",
    "REVIEW_ACCEPTED",
    "REVIEW_REJECTED",
]
TravelRuleStatus = Literal["NOT_REQUIRED", "PENDING", "PASSED", "FAILED", "REVIEW"]
TransferOutOrderStatus = Literal[
    "AUDITING",
    "SIGNING",
    "SIGN_FAILED",
    "SIGNING_REJECTED",
    "TRANSITING",
    "BROADCAST_SUCCESS",
    "SUCCEED",
    "FAILED",
    "EXPIRED",
    "SUBMIT_FAILED",
    "CONFIRMING",
    "COMPLIANCE_PENDING",
    "TRAVEL_RULE_PENDING",
    "MANUAL_REVIEW_PENDING",
    "VASP_MISMATCH_PENDING",
    "REJECTED",
    "CANCELLED",
]
TransferInOrderStatus = Literal[
    "PROCESSING",
    "CONFIRMING",
    "SUCCEED",
    "FAILED",
    "MISMATCH",
    "EXPIRED",
    "COMPLIANCE_HOLD",
    "PENDING_REVIEW",
    "REVIEW_ACCEPTED",
    "REVIEW_REJECTED",
]
CallbackStatus = Literal["TRANSITING", "SUCCEED", "FAILED"]
TxType = Literal[
    "TRANSFER_IN",
    "TRANSFER_OUT",
    "WITHDRAW",
    "ALLOCATE_IN",
    "ALLOCATE_OUT",
    "POOL_IN",
    "POOL_OUT",
    "GAS_OUT",
    "FEE_OUT",
    "DEPLOY",
]
MerchantStatus = Literal["PENDING", "ACTIVE", "FROZEN", "CANCELLED"]
KybStatus = Literal[
    "DRAFT",
    "PENDING_SCREENING",
    "SUBMITTED",
    "NEED_SUPPLEMENT",
    "APPROVED",
    "REJECTED",
    "ADMIN_REJECTED",
    "CANCELLED",
]
UserRole = Literal[
    "MERCHANT_STAFF",
    "MERCHANT_OWNER",
    "MERCHANT_ADMIN",
    "MERCHANT_FUND_OPERATOR",
    "MERCHANT_ANYCALL_OPERATOR",
]
ConsoleUserState = Literal["SUSPENDING", "ACTIVE", "INACTIVE"]
CallbackEventType = Literal[
    "authorization.created",
    "authorization.revoked",
    "authorization.expired",
    "transaction.completed",
    "transaction.failed",
]

# ============ OAuth Types ============


class OAuthToken(TypedDict):
    accessToken: str
    refreshToken: str
    expiresIn: int
    tokenType: str


class AuthorizationResult(TypedDict, total=False):
    authorizationId: str
    authorizeUrl: str
    expiresIn: int


class GetAuthorizationUrlRequest(TypedDict, total=False):
    permissions: List[str]
    state: str
    callback: str
    token: str
    #: Deprecated: never sent to the gateway; use ``callback``.
    redirectUri: str


class GetAuthorizationUrlResult(TypedDict):
    authorizeUrl: str
    expiresIn: int


# ============ Treasury Unit Types ============


class CoinInfo(TypedDict):
    coinId: str
    network: str


class FundControlRule(TypedDict):
    guardians: List[str]
    threshold: str
    perTransferLimit: str
    dailyTransferLimit: str


class FundControl(TypedDict):
    coinId: str
    fundControlRules: List[FundControlRule]


class ManagerConfig(TypedDict):
    coinId: str
    fundControlRules: List[FundControlRule]


class WhiteListCreateRequestRequired(TypedDict):
    network: str
    address: str


class WhiteListCreateRequest(WhiteListCreateRequestRequired, total=False):
    alias: str


class AnyCallRule(TypedDict):
    guardians: List[str]
    threshold: str
    allowedCommands: List[str]


class WhitelistRule(TypedDict):
    accounts: List[str]
    addresses: List[WhiteListCreateRequest]


class AccountFundControl(TypedDict):
    accountId: int
    fundControls: List[FundControl]


class CustomUnitDTO(TypedDict):
    accountName: str
    accountType: VaultAccountType


class CreateTreasuryUnitRequestRequired(TypedDict):
    unitName: str
    businessScope: BusinessScope
    topology: Topology
    coinIds: List[CoinInfo]
    primaryManager: List[FundControl]
    payoutManager: List[FundControl]


class CreateTreasuryUnitRequest(CreateTreasuryUnitRequestRequired, total=False):
    businessPurpose: str
    autoSignUrl: str
    primaryWhiteList: List[WhiteListCreateRequest]
    primaryAnycallRules: List[AnyCallRule]
    thirdPartyEcode: str
    remark: str
    payinAnycallRules: List[AnyCallRule]
    payoutAnycallRules: List[AnyCallRule]


class CreateCustomUnitRequestRequired(TypedDict):
    unitName: str
    coinIds: List[CoinInfo]
    fundControls: List[List[FundControl]]


class CreateCustomUnitRequest(CreateCustomUnitRequestRequired, total=False):
    topology: Topology
    businessScope: BusinessScope
    isSmart: bool
    businessPurpose: str
    customUnitDTOs: List[CustomUnitDTO]
    whitelistRules: List[WhitelistRule]
    thirdPartyEcode: str
    remark: str


class TreasuryUnit(TypedDict, total=False):
    id: int
    ecode: str
    projectId: int
    name: str
    ubo: str
    custodyServiceMode: str
    topology: Topology
    coinIds: List[CoinInfo]
    accounts: List[Dict[str, Any]]
    businessPurpose: str
    status: str
    sort: int
    creationType: CreationType
    developerId: str
    creatorId: int
    remark: str
    createTime: str
    updateTime: str


#: Response of ``create_treasury_unit`` (identical shape to ``TreasuryUnit``).
CreateTreasuryUnitResponse = TreasuryUnit


class LegacyCreateTreasuryUnitResponse(TypedDict, total=False):
    """Deprecated legacy shape; fields never appeared in real responses."""

    id: int
    name: str
    ecode: str
    vaultCode: str
    groupCode: str
    custodialBusinessScope: str
    networks: List[str]
    status: str
    gmaId: str
    caaFactoryAddresses: List[Dict[str, Any]]
    factoryStatus: int
    sort: int
    remark: str
    createTime: str
    updateTime: str


class GetUnitAddressRequest(TypedDict, total=False):
    unitId: int
    accountType: AccountType
    pageSize: int
    pageNum: int
    coinId: str
    network: str


class CreateUnitAddressRequest(TypedDict):
    unitId: int
    accountType: AccountType
    network: str
    coinId: str
    number: int


class ProjectUnitAccountAddress(TypedDict, total=False):
    id: int
    ecode: str
    vaultCode: str
    projectId: int
    address: str
    vaultAccountId: str
    cusAccountId: int
    treasuryUnitId: int
    coinId: str
    network: str
    series: Union[AddressSeries, str]
    addressIndex: int
    alias: str
    isSmart: int
    isContract: int
    status: Union[AddressStatus, int]
    accountType: AccountType
    available: int
    holdAmount: float
    holdFrozen: int
    riskLevel: Union[RiskLevel, str]
    riskScore: str
    riskCheckTime: str
    expireTime: int
    userId: str
    lastUsedTime: str
    coolingEndTime: str
    createTime: str
    updateTime: str


#: Compatibility alias for ``ProjectUnitAccountAddress``.
UnitAddress = ProjectUnitAccountAddress


class AccountAddressVO(TypedDict, total=False):
    id: int
    ecode: str
    vaultCode: str
    projectId: int
    address: str
    alias: str
    accountId: str
    cusAccountId: int
    treasuryUnitId: int
    coinId: str
    network: str
    isSmart: int
    isContract: int
    status: Union[AddressStatus, int]
    holdAmount: float
    riskLevel: Union[RiskLevel, str]
    riskScore: str
    accountType: AccountType
    createTime: str
    updateTime: str
    balance: str


class UnitAccount(TypedDict, total=False):
    id: int
    ecode: str
    vaultCode: str
    vaultAccountId: str
    projectId: int
    treasuryUnitId: int
    accountName: str
    fundFlowCode: str
    anycallCode: str
    autoSignUrl: str
    balance: float
    freezeBalance: float
    holdBalance: float
    coinId: str
    network: str
    type: AccountType
    accountType: VaultAccountType
    status: int
    income: float
    outcome: float
    isSmart: bool
    remark: str
    createTime: str
    updateTime: str


# ============ Pooling Types ============


class PoolingRequestRequired(TypedDict):
    unitId: int
    fromAccountId: int
    address: str
    amount: float
    coinId: str
    network: str


class PoolingRequest(PoolingRequestRequired, total=False):
    lang: LangCode
    note: str
    includes: List[str]
    excludes: List[str]


# ============ Payout Types ============


class PayToRequired(TypedDict):
    to: str
    amount: float


class PayTo(PayToRequired, total=False):
    kyaRiskScore: float
    ruleNames: List[str]


class TravelRulePayload(TypedDict, total=False):
    beneficiaryType: Literal["NATURAL", "LEGAL"]
    beneficiaryName: str
    beneficiaryDob: str
    beneficiaryIdNumber: str
    beneficiaryIdType: str
    beneficiaryNationality: str
    beneficiaryLegalName: str
    beneficiaryLegalRegistrationNo: str
    beneficiaryLegalCountry: str
    beneficiaryVaspDid: str
    beneficiaryVaspName: str


class TravelRuleRequest(TypedDict, total=False):
    referenceId: str
    payload: TravelRulePayload


class CreatePayoutRequestRequired(TypedDict):
    payTo: List[PayTo]
    fromAccountId: int
    unitId: int
    coinId: str
    network: str
    fromAddress: str
    orderId: str
    merchantType: MerchantType


class CreatePayoutRequest(CreatePayoutRequestRequired, total=False):
    operation: PayoutOperation
    toCusAccountId: int
    username: str
    userId: str
    note: str
    lang: LangCode
    initiator: str
    travelRule: TravelRuleRequest


# ============ Task Types ============


class SubmitTaskRequestRequired(TypedDict):
    confirmed: bool


class SubmitTaskRequest(SubmitTaskRequestRequired, total=False):
    signatures: Dict[str, List[str]]


class TaskListQuery(TypedDict, total=False):
    pageNum: int
    pageSize: int
    businessId: str
    taskType: Union[Literal["orders", "issues"], str]
    taskId: str
    state: Union[AuditTaskStatus, str]


class TaskDetailQuery(TypedDict):
    businessId: str
    taskType: Union[Literal["orders", "issues"], str]


class WCCIPCmdAuditTask(TypedDict, total=False):
    id: int
    taskId: str
    vaultCode: str
    projectId: int
    accountId: str
    accountType: VaultAccountType
    submitter: str
    ecode: str
    cmdType: str
    cmdBasic: Dict[str, Any]
    cmdForm: Dict[str, Any]
    businessId: str
    state: Union[AuditTaskStatus, str]
    businessType: str
    taskType: str
    createTime: str
    updateTime: str
    signContent: str
    signContentKeyMapping: str
    total: int
    threshold: int
    signers: List[str]
    algoType: AlgoType
    initiator: str
    taskOperation: Union[TaskOperation, str]
    signersLevel: int
    coinId: str
    unitName: str
    accountName: str
    includes: List[str]
    sponsored: bool
    remark: str


#: Payout result is an audit task.
AuditTask = WCCIPCmdAuditTask


# ============ Query Types ============


class QueryConditionRequired(TypedDict):
    key: str
    value: Union[str, int, float, Dict[str, Any], List[Any]]


class QueryCondition(QueryConditionRequired, total=False):
    oper: Literal["=", "!=", ">", "<", "like"]
    join: Literal["and", "or"]


class PaginationQuery(TypedDict, total=False):
    pageIndex: int
    pageSize: int
    sortFields: str
    queryList: List[QueryCondition]


class PageRequest(TypedDict, total=False):
    pageSize: int
    pageNum: int
    sortFields: str


# ============ Activity Types ============


class ProjectUnitActivity(TypedDict, total=False):
    id: int
    ecode: str
    projectId: int
    treasuryUnitId: int
    ledgerId: int
    cusAccountId: int
    accountType: str
    cpAccountId: int
    coinId: str
    network: str
    type: str
    amount: float
    direction: Union[ActivityDirection, str]
    orderId: str
    businessId: str
    status: Union[ActivityStatus, str]
    travelRuleStatus: Union[TravelRuleStatus, str]
    kytStatus: str
    kyaStatus: str
    createTime: str
    updateTime: str


# ============ Transfer Order Types ============


class ProjectUnitTransferOutOrder(TypedDict, total=False):
    id: int
    ecode: str
    vaultCode: str
    projectId: int
    treasuryUnitId: int
    ledgerId: int
    cusAccountId: int
    address: str
    coinId: str
    network: str
    businessScope: Union[BusinessScope, str]
    travelRuleReferenceId: str
    travelRulePayload: str
    travelRuleStatus: str
    travelRuleCheckStatus: Union[TravelRuleStatus, str]
    travelRuleCheckPayload: str
    kytStatus: str
    kytRiskScore: float
    kytPayload: str
    kyaRiskScore: float
    complianceProvider: str
    orderId: str
    txId: str
    fee: str
    callbackStatus: Union[CallbackStatus, str]
    createTime: str
    updateTime: str
    taskId: str
    inputAmount: str
    totalAmount: float
    fundFlowCode: str
    orderState: Union[TransferOutOrderStatus, str]
    payToList: List[PayTo]
    note: str
    businessId: str
    txCount: int
    failReason: str
    taskInitiator: str
    source: str
    taskOperation: str
    vaspDid: str
    vaspName: str
    vaspReviewStatus: str
    vaspReviewedBy: str
    vaspReviewedAt: str


class ProjectUnitTransferInOrder(TypedDict, total=False):
    id: int
    ecode: str
    vaultCode: str
    projectId: int
    treasuryUnitId: int
    ledgerId: int
    cusAccountId: int
    address: str
    coinId: str
    network: str
    businessScope: Union[BusinessScope, str]
    travelRuleReferenceId: str
    travelRulePayload: str
    travelRuleStatus: str
    travelRuleCheckStatus: Union[TravelRuleStatus, str]
    travelRuleCheckPayload: str
    kytStatus: str
    kytRiskScore: float
    kytPayload: str
    kyaRiskScore: float
    complianceProvider: str
    orderId: str
    txId: str
    fee: str
    callbackStatus: Union[CallbackStatus, str]
    createTime: str
    updateTime: str
    cpAddress: str
    amount: float
    orderState: Union[TransferInOrderStatus, str]
    type: int
    note: str
    initiator: int


# ============ Fund Record Types ============


class ProjectUnitFundRecord(TypedDict, total=False):
    id: int
    ecode: str
    projectId: int
    treasuryUnitId: int
    cusAccountId: int
    txId: str
    orderId: str
    coinId: str
    network: str
    fromAddr: str
    toAddr: str
    direction: Union[ActivityDirection, str]
    amount: float
    preBalance: float
    postBalance: float
    fee: str
    txType: Union[TxType, str]
    createTime: str


class ProjectUnitLedgerFundRecord(TypedDict, total=False):
    id: int
    ecode: str
    projectId: int
    treasuryUnitId: int
    ledgerId: int
    txId: str
    orderId: str
    coinId: str
    network: str
    amount: float
    preBalance: float
    postBalance: float
    fee: str
    txType: Union[TxType, str]
    createTime: str


# ============ Merchant & User Types ============


class OwnerUserRequired(TypedDict):
    email: str
    password: str


class OwnerUser(OwnerUserRequired, total=False):
    publicKey: str


class MerchantRegisterRequestRequired(TypedDict):
    legalName: str
    appId: str


class MerchantRegisterRequest(MerchantRegisterRequestRequired, total=False):
    alias: str
    email: str
    dbaName: str
    jurisdiction: str
    registrationNumber: str
    dateOfIncorporation: str
    taxId: str
    entityType: str
    networks: List[str]
    owner: OwnerUser


class Merchant(TypedDict, total=False):
    id: int
    code: str
    merchantName: str
    source: CreationType
    alias: str
    status: MerchantStatus
    kybStatus: KybStatus
    email: str
    sumsubApplicantId: str
    jurisdiction: str
    registrationNumber: str
    dateOfIncorporation: str
    taxId: str
    entityType: str
    dbaName: str
    creatorId: int
    createTime: str
    updateTime: str


class MerchantRegisterResult(TypedDict, total=False):
    ecode: str
    vaultCode: str
    authorizedId: str
    resourceAccessKey: Optional[str]
    alreadyExists: bool
    merchant: Merchant


class AddUserRequestRequired(TypedDict):
    email: str
    password: str


class AddUserRequest(AddUserRequestRequired, total=False):
    publicKey: str
    ecode: str
    role: UserRole


class StaffDTO(TypedDict):
    userId: int
    userName: str
    userEmail: str
    publicKey: str


class MerchantBoard(TypedDict, total=False):
    id: int
    ecode: str
    projectId: int
    userInfos: List[StaffDTO]
    threshold: int
    status: str
    creatorUserId: int
    createTime: str
    updateTime: str


class InitBoardRequestRequired(TypedDict):
    guardians: List[str]
    threshold: int


class InitBoardRequest(InitBoardRequestRequired, total=False):
    lang: LangCode
    note: str


class UpdateBoardRequest(TypedDict, total=False):
    guardians: List[str]
    threshold: int
    businessId: str
    lang: LangCode
    note: str
    #: Signature window in **minutes** (custody default 1440).
    validUntilTime: int


# ============ Add Coins / Fund Control / Whitelist ============


class AddUnitCoinsRequestRequired(TypedDict):
    treasuryUnitId: int
    coinIds: List[CoinInfo]


class AddUnitCoinsRequest(AddUnitCoinsRequestRequired, total=False):
    accountFundControls: List[AccountFundControl]
    note: str


class FundControlUpdateRequestRequired(TypedDict):
    cusAccountId: int
    treasuryUnitId: int
    fundControls: List[FundControl]


class FundControlUpdateRequest(FundControlUpdateRequestRequired, total=False):
    businessId: str
    note: str


class WhitelistUpdateRequestRequired(TypedDict):
    treasuryUnitId: int
    cusAccountId: int


class WhitelistUpdateRequest(WhitelistUpdateRequestRequired, total=False):
    addItems: List[WhiteListCreateRequest]
    removeItems: List[WhiteListCreateRequest]
    allowListEnabled: str
    businessId: str
    lang: LangCode
    note: str


# ============ Console User Types ============


class ConsoleUser(TypedDict, total=False):
    id: int
    username: str
    password: str
    email: str
    phone: str
    pk: str
    state: Union[ConsoleUserState, str]
    apiFlag: bool
    ecode: str
    isSetPassword: bool
    loginTime: str
    logoutTime: str
    createTime: str
    updateTime: str


# ============ Callback Types ============

#: Pure business data (metadata lives in request headers).
CallbackPayload = Dict[str, Any]


class CallbackRequest(TypedDict):
    headers: Mapping[str, str]
    body: CallbackPayload


# ============ Webhook Types ============


class WebhookRegisterInput(TypedDict):
    url: str
    eventTypes: List[str]


class Webhook(TypedDict, total=False):
    id: str
    url: str
    eventTypes: List[str]
    isActive: bool
    secret: str


class WebhookUpdateInput(TypedDict, total=False):
    url: str
    eventTypes: List[str]
    isActive: bool


__all__ = [
    "ApiResponse",
    "OrderItem",
    "PaginatedResponse",
    "BasicInfo",
    "BasicInfoWithAuthorization",
    "BusinessScope",
    "Topology",
    "AccountType",
    "VaultAccountType",
    "CreationType",
    "TreasuryUnitStatus",
    "AddressStatus",
    "AddressSeries",
    "RiskLevel",
    "PayoutOperation",
    "MerchantType",
    "LangCode",
    "AuditTaskStatus",
    "AlgoType",
    "TaskOperation",
    "ActivityDirection",
    "ActivityStatus",
    "TravelRuleStatus",
    "TransferOutOrderStatus",
    "TransferInOrderStatus",
    "CallbackStatus",
    "TxType",
    "MerchantStatus",
    "KybStatus",
    "UserRole",
    "ConsoleUserState",
    "CallbackEventType",
    "OAuthToken",
    "AuthorizationResult",
    "GetAuthorizationUrlRequest",
    "GetAuthorizationUrlResult",
    "CoinInfo",
    "FundControlRule",
    "FundControl",
    "ManagerConfig",
    "WhiteListCreateRequest",
    "AnyCallRule",
    "WhitelistRule",
    "AccountFundControl",
    "CustomUnitDTO",
    "CreateTreasuryUnitRequest",
    "CreateCustomUnitRequest",
    "TreasuryUnit",
    "CreateTreasuryUnitResponse",
    "LegacyCreateTreasuryUnitResponse",
    "GetUnitAddressRequest",
    "CreateUnitAddressRequest",
    "ProjectUnitAccountAddress",
    "UnitAddress",
    "AccountAddressVO",
    "UnitAccount",
    "PoolingRequest",
    "PayTo",
    "TravelRulePayload",
    "TravelRuleRequest",
    "CreatePayoutRequest",
    "SubmitTaskRequest",
    "TaskListQuery",
    "TaskDetailQuery",
    "WCCIPCmdAuditTask",
    "AuditTask",
    "QueryCondition",
    "PaginationQuery",
    "PageRequest",
    "ProjectUnitActivity",
    "ProjectUnitTransferOutOrder",
    "ProjectUnitTransferInOrder",
    "ProjectUnitFundRecord",
    "ProjectUnitLedgerFundRecord",
    "OwnerUser",
    "MerchantRegisterRequest",
    "Merchant",
    "MerchantRegisterResult",
    "AddUserRequest",
    "StaffDTO",
    "MerchantBoard",
    "InitBoardRequest",
    "UpdateBoardRequest",
    "AddUnitCoinsRequest",
    "FundControlUpdateRequest",
    "WhitelistUpdateRequest",
    "ConsoleUser",
    "CallbackPayload",
    "CallbackRequest",
    "WebhookRegisterInput",
    "Webhook",
    "WebhookUpdateInput",
]
