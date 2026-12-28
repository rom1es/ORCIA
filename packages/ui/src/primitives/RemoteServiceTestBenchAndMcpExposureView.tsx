import React from "react";
import {
  AdminMcpTestBenchCard,
  type AdminMcpTestBenchLabels,
  type UiDiscoveredCapabilityItem,
  type UiTestBenchStepItem,
} from "./AdminMcpTestBenchCard";
import {
  SpaceGovernedMcpExposureCard,
  type SpaceGovernedMcpExposureLabels,
} from "./SpaceGovernedMcpExposureCard";

export type { UiDiscoveredCapabilityItem, UiTestBenchStepItem };

export interface RemoteServiceTestBenchLabels
  extends AdminMcpTestBenchLabels,
    SpaceGovernedMcpExposureLabels {
  readonly testWithPersonalTokenCta: string;
}

export interface RemoteServiceTestBenchAndMcpExposureViewProps {
  readonly endpointUrl: string;
  readonly steps: readonly UiTestBenchStepItem[];
  readonly discoveredCapabilities: readonly UiDiscoveredCapabilityItem[];
  readonly canActivate: boolean;
  readonly mcpExposed: boolean;
  readonly exposedToolNames: readonly string[];
  readonly labels: RemoteServiceTestBenchLabels;
  readonly isTesting?: boolean;
  readonly isSavingMcp?: boolean;
  readonly onRunTestBench?: () => void;
  readonly onActivateService?: () => void;
  readonly onToggleMcpExposure?: (nextExposed: boolean) => void;
}

export const RemoteServiceTestBenchAndMcpExposureView: React.FC<
  RemoteServiceTestBenchAndMcpExposureViewProps
> = ({
  endpointUrl,
  steps,
  discoveredCapabilities,
  canActivate,
  mcpExposed,
  exposedToolNames,
  labels,
  isTesting = false,
  isSavingMcp = false,
  onRunTestBench,
  onActivateService,
  onToggleMcpExposure,
}) => {
  return (
    <section
      aria-label={labels.heading}
      data-testid="remote-service-test-bench"
      className="orcia-ds-page text-[var(--orcia-text-primary)]"
    >
      <AdminMcpTestBenchCard
        endpointUrl={endpointUrl}
        steps={steps}
        discoveredCapabilities={discoveredCapabilities}
        canActivate={canActivate}
        labels={labels}
        isTesting={isTesting}
        isSavingMcp={isSavingMcp}
        onRunTestBench={onRunTestBench}
        onActivateService={onActivateService}
      />

      <SpaceGovernedMcpExposureCard
        mcpExposed={mcpExposed}
        exposedToolNames={exposedToolNames}
        labels={labels}
        isSavingMcp={isSavingMcp}
        onToggleMcpExposure={onToggleMcpExposure}
      />
    </section>
  );
};
