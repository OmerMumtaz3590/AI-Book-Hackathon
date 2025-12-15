---
id: 2
title: Update Physical AI Constitution
stage: constitution
date: 2025-12-07
surface: agent
model: claude-sonnet-4-5-20250929
feature: none
branch: master
user: unknown
command: /sp.constitution
labels: ["constitution", "robotics", "education"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
- .specify/memory/constitution.md
tests:
- null
---
## Prompt

```text
/sp.constitution

Project: Physical AI & Humanoid Robotics

Purpose:
Guide the creation of accurate, clear, and reproducible content on embodied AI and humanoid robot control using ROS 2, Gazebo/Unity, NVIDIA Isaac, and VLA systems.

Core Principles:
- Technical accuracy (aligned with official docs)
- Clarity for AI/CS students
- Reproducibility of all steps
- Avoid hallucinated APIs or capabilities

Scope:
Module 1 — ROS 2
- Nodes, topics, services, rclpy bridges, URDF

Module 2 — Digital Twin
- Gazebo physics, Unity interaction, sensor simulation

Module 3 — NVIDIA Isaac
- Isaac Sim, synthetic data, Isaac ROS, VSLAM, Nav2

Module 4 — VLA
- Whisper voice commands, LLM planning, ROS 2 action sequencing

Capstone:
Autonomous humanoid robot that:
- Accepts a voice command
- Plans actions via LLM
- Navigates with Nav2
- Identifies an object
- Manipulates it

Constraints:
- Content must be concise, accurate, and technically grounded.
- Use consistent terminology across platforms.

Success Criteria:
- No hallucinated technical details
- Reproducible workflows
- Coherent across modules
- Suitable for advanced AI/CS students
```

## Response snapshot

Updated the project constitution at .specify/memory/constitution.md with specific principles for the Physical AI & Humanoid Robotics project. The new constitution includes six core principles: Technical Accuracy, Content Clarity for AI/CS Students, Reproducibility of All Steps, No Hallucinated APIs or Capabilities, Cross-Module Coherence, and Practical Implementation Focus. Added sections for Technology Stack Requirements and Development Workflow specific to robotics platforms (ROS 2, NVIDIA Isaac, Gazebo/Unity, VLA systems). The constitution is version 1.0.0 and replaces all template placeholders with project-specific content.

## Outcome

- ✅ Impact: Updated constitution with 6 core principles specific to Physical AI & Humanoid Robotics project
- 🧪 Tests: N/A
- 📁 Files: .specify/memory/constitution.md updated
- 🔁 Next prompts: N/A
- 🧠 Reflection: Constitution now properly reflects the specific requirements for the Physical AI & Humanoid Robotics project with clear technical and educational guidelines.

## Evaluation notes (flywheel)

- Failure modes observed: N/A
- Graders run and results (PASS/FAIL): N/A
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A