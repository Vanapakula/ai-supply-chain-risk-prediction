// Friendly aliases over the generated OpenAPI types (src/api/schema.d.ts — never hand-edit that file).
import type { components } from './schema'

type S = components['schemas']

export type Meta = S['Meta']
export type SignalStatus = S['SignalStatus']
export type DashboardSummary = S['DashboardSummary']
export type BandCounts = S['BandCounts']
export type SupplierListItem = S['SupplierListItem']
export type SupplierPage = S['SupplierPage']
export type SupplierDetail = S['SupplierDetail']
export type SupplierTrend = S['SupplierTrend']
export type ShipmentListItem = S['ShipmentListItem']
export type ShipmentPage = S['ShipmentPage']
export type ShipmentDetail = S['ShipmentDetail']
export type Assessment = S['Assessment']
export type Evidence = S['Evidence']
export type AlertListItem = S['AlertListItem']
export type AlertPage = S['AlertPage']
export type AlertDetail = S['AlertDetail']
export type AlertUpdate = S['AlertUpdate']
export type NoteOut = S['NoteOut']
export type AuditEventOut = S['AuditEventOut']
export type AuditPage = S['AuditPage']
export type AnomalyOut = S['AnomalyOut']
export type ExternalEventOut = S['ExternalEventOut']
export type NetworkGraph = S['NetworkGraph']
export type NetworkNode = S['NetworkNode']
export type NetworkNeighbor = S['NetworkNeighbor']
export type ImportResult = S['ImportResult']
export type ResetResult = S['ResetResult']
export type ModelReport = S['ModelReport']
export type SignalRefreshResult = S['SignalRefreshResult']
export type ErrorItem = S['ErrorItem']

export type Band = 'low' | 'medium' | 'high' | 'critical'
export type PersonaId = 'viewer' | 'planner' | 'analyst' | 'risk_manager' | 'demo_admin'
