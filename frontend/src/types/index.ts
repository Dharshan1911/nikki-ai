export interface AgentRunResponse {
  task_id: string;
  status: string;
  agent_name: string;
  message: string | null;
  approval_id: string | null;
}

export interface AgentTask {
  id: string;
  agent_name: string;
  status: string;
  input_message: string;
  result: { output?: string; data?: unknown } | null;
  error: string | null;
}

export interface Conversation {
  id: string;
  title: string;
  channel: string;
  created_at: string;
}

export interface SystemMetrics {
  cpu_percent: number;
  memory_percent: number;
  memory_available_mb: number;
  disk_percent: number;
  load_average: number[];
}

export interface Approval {
  id: string;
  action_type: string;
  risk_level: string;
  summary: string;
  status: string;
  created_at: string;
}

export interface AuditLog {
  id: string;
  actor: string;
  action_type: string;
  resource: string | null;
  outcome: string;
  created_at: string;
}

export interface RepositoryScore {
  full_name: string;
  stars: number;
  forks: number;
  maintenance_score: number;
  recommendation_reason: string;
}

export interface GitHubResearch {
  query_id: string;
  repositories: RepositoryScore[];
  best_repository: RepositoryScore | null;
}

export interface ArchitecturePlan {
  name: string;
  description: string;
  stack: string[];
  modules: { name: string; role: string }[];
  estimated_files: number;
}

export interface PiHost {
  id: string;
  name: string;
  host: string;
  port: number;
  username: string;
}
