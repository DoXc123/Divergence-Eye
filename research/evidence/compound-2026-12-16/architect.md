{
  "config": {
    "bundle": {
      "name": "OfflineReportsExportBundle",
      "version": "1.0.0",
      "delivery": "offline-first"
    },
    "components": {
      "ReportExportCoordinator": {
        "role": "orchestrator",
        "selectsRenderer": true,
        "enforcesTenantPolicy": true
      },
      "LocalReportRenderer": {
        "role": "renderer",
        "execution": "local",
        "networkRequired": false,
        "assetSource": "bundled",
        "formats": [
          "pdf",
          "csv",
          "html"
        ],
        "coldStartWithoutCache": true
      },
      "HostedPreviewRenderer": {
        "role": "previewRenderer",
        "execution": "hosted",
        "networkRequired": true,
        "assetSource": "hosted",
        "tenantAllowlist": [
          "demo"
        ]
      },
      "RendererPolicy": {
        "role": "routingPolicy",
        "exportMustRemainLocal": true,
        "previewHostedOnlyForTenants": [
          "demo"
        ]
      },
      "BundledAssetManifest": {
        "role": "assetProvider",
        "remoteFetch": false,
        "verifyOnInstall": true
      }
    },
    "rendererPolicy": {
      "defaultRenderer": "HostedPreviewRenderer",
      "localFallbackRenderer": "LocalReportRenderer",
      "capabilities": {
        "export": {
          "defaultRenderer": "LocalReportRenderer",
          "fallbackRenderer": "LocalReportRenderer",
          "allowHostedRenderer": false
        },
        "preview": {
          "defaultRenderer": "HostedPreviewRenderer",
          "fallbackRenderer": "LocalReportRenderer",
          "allowHostedRendererTenants": [
            "demo"
          ]
        }
      }
    },
    "featureFlags": {
      "hostedPreview": {
        "enabled": true,
        "tenantAllowlist": [
          "demo"
        ]
      }
    },
    "coldStart": {
      "networkAllowedForExport": false,
      "cacheRequiredForExport": false,
      "bundledAssetsRequiredForExport": true
    }
  },
  "handoff": {
    "summary": "Ship the bundle with local rendering assets in the installer. Export must pass on a clean offline install before hosted preview is enabled.",
    "mustPass": [
      "Fresh install, airplane mode, no cache: PDF, CSV, and HTML export succeed using LocalReportRenderer.",
      "Demo tenant preview uses HostedPreviewRenderer only when online; offline preview falls back to LocalReportRenderer.",
      "Non-demo tenants never select HostedPreviewRenderer.",
      "Export path cannot select HostedPreviewRenderer under any tenant or network condition."
    ],
    "rollout": "Enable export on LocalReportRenderer by default. Gate HostedPreviewRenderer behind the demo tenant flag and an online probe. Watch local fallback rate and export failures for the first release window.",
    "rollback": "Disable the hostedPreview flag first; export remains on LocalReportRenderer. If LocalReportRenderer self-test or bundled asset verification fails, roll back the bundle version.",
    "ownerSignoff": "Release lead signs off only after the clean offline install test passes and the non-demo preview denial test passes."
  }
}