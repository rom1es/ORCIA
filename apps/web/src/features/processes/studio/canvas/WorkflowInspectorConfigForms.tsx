import React from "react";
import type { ProcessStudio2dLabels } from "../../../../i18n/locales/process_studio_2d_labels";
import type { AutonomyLevel, WorkflowCanvasNode } from "./workflowGraphAdapter";

export interface WorkflowInspectorConfigFormsProps {
  readonly node: WorkflowCanvasNode;
  readonly readOnly: boolean;
  readonly labels: ProcessStudio2dLabels;
  readonly onUpdateNode: (patch: Partial<WorkflowCanvasNode>) => void;
}

export function WorkflowInspectorConfigForms({
  node,
  readOnly,
  labels,
  onUpdateNode,
}: WorkflowInspectorConfigFormsProps): React.ReactElement {
  const ins = labels.inspector;
  const updateConfig = (key: string, value: unknown) => {
    onUpdateNode({ config: { ...node.config, [key]: value } });
  };
  const str = (key: string): string =>
    typeof node.config[key] === "string" ? (node.config[key] as string) : "";

  if (node.kind === "fixed_action") {
    return (
      <div className="space-y-3">
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.sourceSystemField}</span>
          <input
            type="text"
            disabled={readOnly}
            value={str("sourceSystem")}
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            onChange={(e) => updateConfig("sourceSystem", e.target.value)}
            className="orcia-ds-input w-full"
          />
        </label>
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.operationSummaryField}</span>
          <textarea
            disabled={readOnly}
            rows={3}
            value={str("operationSummary")}
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            onChange={(e) => updateConfig("operationSummary", e.target.value)}
            className="orcia-ds-input w-full"
          />
        </label>
      </div>
    );
  }

  if (node.kind === "ai_action") {
    const autonomy = (node.config.autonomyLevel as AutonomyLevel | undefined) ?? "balanced";
    return (
      <div className="space-y-3">
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.aiObjectiveField}</span>
          <textarea
            disabled={readOnly}
            data-testid="inspector-ai-objective-input"
            rows={3}
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            value={str("aiObjective")}
            onChange={(e) => updateConfig("aiObjective", e.target.value)}
            className="orcia-ds-input w-full"
          />
        </label>
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.autonomyLevelField}</span>
          <select
            disabled={readOnly}
            data-testid="inspector-autonomy-select"
            value={autonomy}
            onChange={(e) => updateConfig("autonomyLevel", e.target.value as AutonomyLevel)}
            className="orcia-ds-input w-full"
          >
            <option value="prudent">{ins.autonomyPrudent}</option>
            <option value="balanced">{ins.autonomyBalanced}</option>
            <option value="creative">{ins.autonomyCreative}</option>
          </select>
        </label>
      </div>
    );
  }

  if (node.kind === "fixed_rule") {
    const uiRule =
      node.config.ui_rule && typeof node.config.ui_rule === "object"
        ? (node.config.ui_rule as Record<string, unknown>)
        : {};
    const updateRule = (key: string, value: unknown) => {
      updateConfig("ui_rule", { ...uiRule, [key]: value });
    };
    return (
      <div className="space-y-3">
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.ruleModeField}</span>
          <input
            type="text"
            disabled={readOnly}
            value={typeof uiRule.ruleMode === "string" ? uiRule.ruleMode : "markdown_contract_runner"}
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            onChange={(e) => updateRule("ruleMode", e.target.value)}
            className="orcia-ds-input w-full"
          />
        </label>
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.conditionTextField}</span>
          <textarea
            disabled={readOnly}
            rows={3}
            value={typeof uiRule.conditionText === "string" ? uiRule.conditionText : ""}
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            onChange={(e) => updateRule("conditionText", e.target.value)}
            className="orcia-ds-input w-full"
          />
        </label>
      </div>
    );
  }

  if (node.kind === "ai_judge") {
    return (
      <div className="space-y-3">
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.judgeInstructionField}</span>
          <textarea
            disabled={readOnly}
            rows={3}
            value={str("judgeInstruction")}
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            onChange={(e) => updateConfig("judgeInstruction", e.target.value)}
            className="orcia-ds-input w-full"
          />
        </label>
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.criteriaField}</span>
          <textarea
            disabled={readOnly}
            rows={2}
            value={str("criteria")}
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            onChange={(e) => updateConfig("criteria", e.target.value)}
            className="orcia-ds-input w-full"
          />
        </label>
      </div>
    );
  }

  if (node.kind === "human_action") {
    return (
      <div className="space-y-3">
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.checkpointQuestionField}</span>
          <textarea
            disabled={readOnly}
            rows={2}
            value={str("checkpointQuestion")}
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            onChange={(e) => updateConfig("checkpointQuestion", e.target.value)}
            className="orcia-ds-input w-full"
          />
        </label>
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.humanQueueField}</span>
          <input
            type="text"
            disabled={readOnly}
            value={str("humanQueue")}
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            onChange={(e) => updateConfig("humanQueue", e.target.value)}
            className="orcia-ds-input w-full"
          />
        </label>
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.humanSlaField}</span>
          <input
            type="text"
            disabled={readOnly}
            value={str("slaLabel")}
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            onChange={(e) => updateConfig("slaLabel", e.target.value)}
            className="orcia-ds-input w-full"
          />
        </label>
      </div>
    );
  }

  return <></>;
}
