# GTFS-RT Arrivals Inspector Design

Date: 2026-07-06

## Overview

This document defines the v1 design for a local browser-based developer tool that ingests GTFS static data plus GTFS-realtime feeds and exposes arrival-focused inspection workflows. The current repository contains a single Python script, [convert_tripupdates.py](C:/Users/theba/Documents/Vibecoding%20projects/gtfs-tools/convert_tripupdates.py), that converts GTFS-rt Trip Updates JSON into an Excel workbook. The v1 tool replaces that batch conversion workflow with a locally hosted web application backed by a local service.

The design is intentionally narrow. v1 focuses on explainable arrival inspection, not generalized operations analytics.

## Goals

- Deliver a locally hosted web app with a browser UI.
- Support up to 3 agency datasets in the same local installation.
- Ingest one GTFS static feed per agency from a local file or URL.
- Configure GTFS-rt feed URLs for Trip Updates, Vehicle Positions, and Alerts per agency.
- Support GTFS-rt feed ingestion in protobuf or JSON.
- Treat Trip Updates as the only source of arrival predictions in v1.
- Provide two primary arrival inspection workflows:
  - stop-level arrivals inspector
  - route/trip investigator
- Persist lightweight configuration and dataset records locally.
- Keep boundaries clean enough to migrate the local backend to a hosted backend later.

## Non-Goals

- No hosted backend in v1.
- No map-first experience in v1.
- No Vehicle Positions-derived arrival inference.
- No system-wide monitoring dashboard in v1.
- No OAuth or complex provider-specific login flows in v1.
- No generalized provider plugin system in v1.
- No block-centric analysis.
- No shape visualization unless later added as a separate mapped workflow.

## Architecture

v1 should use a split local architecture:

- A local backend service owns ingestion, normalization, persistence, polling, correlation, and query APIs.
- A browser frontend owns interaction, workflow state, and presentation.

This is the preferred approach because it preserves a clean service boundary between the UI and the data-processing runtime. The browser UI should behave as a client of a stable local API rather than depending on ingestion internals. That keeps a future hosted-backend migration plausible.

## Top-Level Components

### 1. Agency Dataset Registry

Owns the catalog of agency datasets, limited to 3 in v1. Each agency dataset contains:

- agency identity metadata
- one imported static GTFS dataset record
- RT feed configuration for Trip Updates, Vehicle Positions, and Alerts
- optional per-feed authentication settings
- polling configuration
- per-agency OTP classification settings

### 2. Static GTFS Importer

Imports a GTFS static feed from:

- local file
- URL

The importer should normalize both import sources into the same locally stored dataset record. Downstream code should not care whether the original feed came from a file or URL.

### 3. Realtime Feed Client

Fetches configured GTFS-rt feeds for each agency. Responsibilities:

- fetch protobuf or JSON payloads
- apply optional auth configuration
- support fixed interval polling
- support manual refresh
- record fetch status and staleness

### 4. Feed Adapters

Parses feed payloads into stable internal models. Adapters should be separated by feed type and format, so protobuf-vs-JSON handling does not leak into correlation logic.

### 5. Arrival Correlation Engine

Joins realtime Trip Updates predictions with static GTFS trip and stop context. This is the core analytical boundary in v1 and should remain deterministic and narrowly scoped.

### 6. Query Service

Builds backend responses tailored to the browser workflows:

- stop inspector view model
- route/trip investigator view model
- drill-down detail view model

### 7. Browser UI

Provides:

- agency setup and switching
- static feed import flows
- RT feed configuration
- stop-level arrivals inspector
- route/trip investigator
- OTP toggle and threshold configuration

## Data Ownership and Tenancy

The local app supports up to 3 agency datasets in v1. Each dataset is isolated from the others. A dataset should own its own:

- static feed
- RT feed URLs
- auth settings
- feed polling overrides
- OTP enablement state
- OTP threshold values

Switching agencies should switch the entire data context. Enabling OTP thresholds for one agency should not enable OTP for another agency.

## Realtime Feed Scope

### Supported Feed Types

The ingestion layer must allow configuration for:

- Trip Updates
- Vehicle Positions
- Alerts

### Prediction Source of Truth

Trip Updates is the only arrival prediction source in v1.

Vehicle Positions and Alerts may be configured through the same flexible ingestion layer, but they do not influence arrival prediction logic in v1. This is an explicit anti-scope-creep decision.

### Supported Formats

GTFS-rt feed ingestion must support:

- protobuf
- JSON

Protobuf should be treated as the standard/default case, not a secondary compatibility path.

## Authentication Scope

Most company-hosted feeds are publicly exposed, so unauthenticated feeds are part of the mainline flow. However, v1 must still support API-key-authenticated feeds because that is a real user need.

Authentication should remain narrowly scoped:

- support simple API-key style auth only
- store auth as request-layer configuration per feed
- keep auth concerns out of parsing, correlation, and workflow logic

Because Swiftly is the primary external GTFS-rt provider in scope, the auth model should be designed to support Swiftly-hosted feeds first. The exact Swiftly header contract should be confirmed during implementation against their documentation:

- [Swiftly API Reference](https://docs.goswift.ly/docs/realtime-standalone/d08fc97489edb-swiftly-api-reference)

Out of scope for v1:

- OAuth
- token refresh
- interactive login flows
- multi-step signed request schemes

## Polling and Refresh Behavior

### Global Default

The application has a global polling interval default of 10 seconds.

### Allowed Range

User-configurable polling intervals must be constrained to:

- minimum: 1 second
- maximum: 60 seconds

### Override Rules

Each feed may optionally override the global default. That means polling metadata belongs to feed config, not just agency config.

### Manual Refresh

Each configured feed should also support manual refresh independent of background polling.

## Static Feed Import Behavior

v1 should support:

- import from local file
- import from URL

The resulting imported dataset should be persisted locally as a normalized dataset record. v1 should not rely on the original source continuing to be available at runtime once import completes.

## Primary Workflows

### 1. Agency Dataset Management

The user can:

- create an agency dataset
- import static GTFS data
- configure feed URLs
- configure optional auth
- switch between up to 3 agency datasets

Each dataset behaves like a bounded local workspace for one agency.

### 2. Stop-Level Arrivals Inspector

The stop inspector is limited to one stop at a time in v1.

The user should be able to:

- search/select a stop
- view upcoming arrivals at that stop
- drill into an arrival record

Each arrival row should expose:

- route
- trip
- stop
- scheduled stop time
- predicted stop time
- delay/classification if OTP mode is enabled
- surrounding stop_times context for the trip
- service/date context used to resolve the trip instance

### 3. Route/Trip Investigator

The route/trip investigator is a trip-centric workflow with multiple entry points.

The user should be able to enter through:

- route name
- route ID
- trip ID

Route-based entry should allow selecting a route, then narrowing to a trip.

Trip-based entry should allow directly searching/selecting a trip and opening the same trip detail view.

The trip detail view should show:

- trip identity and route context
- all associated stops for the trip
- the selected stop in the context of that trip
- linked realtime prediction and static schedule context

Stop search does not belong in this investigator. Stop search lives only in the stop-level inspector.

## Internal Data Model Expectations

The backend should normalize imported and fetched data into a stable internal representation:

- static GTFS entities
- normalized realtime feed entities
- joined arrival records

At a minimum, arrival drill-down in v1 should expose these static entities:

- route
- trip
- stop
- stop_times context around the selected stop
- service/date context

The following entities are out of scope or deferred:

- block: out of scope
- shape: deferred unless a future mapped UI makes it useful

## OTP Classification

OTP classification is optional and disabled by default for every agency dataset.

When a user enables OTP classification for an agency:

- the app should prompt them to manually configure thresholds
- those thresholds should be saved per agency dataset
- enabling/configuring one agency should not affect another agency

The comparison baseline is:

- predicted arrival time from realtime Trip Updates
- minus scheduled stop time from the static GTFS feed for the matched trip-stop pair

v1 does not define a global passive threshold default beyond "disabled." Classification exists only after explicit opt-in and explicit threshold configuration.

## Failure Handling

The app should not silently discard or hide important failure states.

### Static Feed Import Failure

- a dataset with a failed static import should not become active for arrival inspection
- import errors should be surfaced clearly to the user

### Realtime Fetch Failure

- preserve the last successful snapshot for the affected feed
- mark the feed state as stale
- expose the fetch failure separately from parsing or auth failures

### Authentication Failure

- auth failures must be distinguishable from network failures
- auth failures must be distinguishable from feed parsing failures

### Unmatched Realtime Records

If a realtime record cannot be matched to static context, it should remain inspectable as unmatched rather than being silently dropped. Unmatched data is often a debugging target for this tool.

## Persistence Strategy

v1 should use the agreed narrow middle ground:

- persist lightweight configuration and dataset records locally
- do not persist derived analytics caches as a first-class optimization surface

Persisted state should include:

- agency dataset registry
- feed URLs
- auth settings
- polling settings
- OTP toggle and thresholds
- imported static dataset records

Derived joined arrival state may be recomputed as needed from persisted static data and active RT fetches.

## Module Design Priorities

These modules should be treated as deep modules with stable interfaces:

- agency dataset registry
- static GTFS importer
- realtime feed client
- feed adapters
- arrival correlation engine
- query service

The main stability goal is to keep UI workflows and provider-specific ingestion logic from becoming tangled.

## Testing Priorities

Tests should focus on externally visible behavior.

High-value test areas:

- static import from file
- static import from URL
- protobuf trip-update ingestion
- JSON trip-update ingestion
- auth configuration behavior at the request layer
- correlation between realtime trip-stop predictions and static stop_times
- route/trip investigator resolution behavior
- stop-level arrival ordering and drill-down detail content
- per-agency OTP toggle and threshold behavior
- stale snapshot and fetch error handling

Lower priority in v1:

- visual/pixel-level UI testing
- shape-related behavior
- advanced analytics aggregation

## Migration Readiness

The local backend should be designed so it can later move behind a hosted deployment boundary with minimal frontend rewrite.

That means:

- the browser UI should consume local APIs, not shared in-process ingestion code
- agency datasets should map cleanly to future tenant/workspace concepts
- importer, feed client, correlation engine, and query service should have explicit interfaces

## Open Implementation Notes

- The current repository is not yet structured as a web app, so implementation will require creating an application skeleton rather than extending an existing frontend/backend layout.
- The current script demonstrates Trip Updates extraction logic but not reusable architecture.
- Swiftly auth details should be verified directly during implementation against their live documentation before finalizing request config behavior.

## Scope Guardrails

The following decisions are deliberate guardrails against scope creep:

- no hosted backend in v1
- no system-wide monitoring dashboard in v1
- no Vehicle Positions-derived arrival inference in v1
- no stop search in the route/trip investigator
- no generalized provider-auth framework in v1
- no complex authentication protocols in v1
- no map or shape visualization in v1

## Summary

v1 is a local browser-based arrivals inspection tool with a local backend service. It supports up to 3 agency datasets, GTFS static import from file or URL, GTFS-rt ingestion in protobuf or JSON, configurable feed polling, optional API-key-style auth, and two bounded arrival workflows: stop inspection and route/trip investigation. Trip Updates remains the sole source of arrival predictions, and all other design choices are constrained to preserve a future backend migration path without broadening the initial scope.
