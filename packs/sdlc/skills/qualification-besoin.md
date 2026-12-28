---
name: Need Qualification
description: Analyzes the raw request, cross-checks it against the Confluence knowledge base, and generates a bounded clarification questionnaire.
x-orcia:
  command_handle: /qualification-besoin
  input_parameters:
    - name: raw_request
      type: string
      required: true
  is_si_write: false
  human_authored_required: false
  status: active
---
# Skill: Need Qualification & Targeted Questionnaire

Analyzes the raw request, cross-checks it against the Confluence knowledge base, and generates a bounded clarification questionnaire (3 to 7 questions).
