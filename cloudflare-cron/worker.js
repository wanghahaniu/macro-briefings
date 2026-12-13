/**
 * Cloudflare Worker: macro-briefings-cron
 * 每个工作日（周一至周五）北京时间 08:15（UTC 00:15）主触发、08:45（UTC 00:45）兜底触发
 * GitHub Actions workflow_dispatch，彻底绕开 GitHub Actions 免费版 schedule 延迟。
 *
 * 需配置的 Worker Secret：
 * - GH_TOKEN: GitHub Fine-grained PAT（仅需 wanghahaniu/macro-briefings 的 Actions: Read and write 权限）
 */

const REPO_OWNER = "wanghahaniu";
const REPO_NAME = "macro-briefings";
const WORKFLOW_FILE = "daily-briefing.yml";

async function triggerGitHubWorkflow(env, sourceLabel) {
  if (!env.GH_TOKEN) {
    console.error(JSON.stringify({ event: "missing_secret", secret: "GH_TOKEN", source: sourceLabel }));
    return { ok: false, status: 500, error: "GH_TOKEN secret is not configured on this Worker." };
  }

  const url = `https://api.github.com/repos/${REPO_OWNER}/${REPO_NAME}/actions/workflows/${WORKFLOW_FILE}/dispatches`;
  const resp = await fetch(url, {
    method: "POST",
    headers: {
      "Authorization": `Bearer ${env.GH_TOKEN}`,
      "Accept": "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "macro-briefings-cron-worker/1.0",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      ref: "main",
      inputs: {
        skip_if_exists: "true",
      },
    }),
  });

  const text = await resp.text();
  const ok = resp.status === 204;
  console.log(JSON.stringify({
    event: "github_dispatch",
    source: sourceLabel,
    status: resp.status,
    ok,
    body: text.slice(0, 300),
    timestamp: new Date().toISOString(),
  }));
  return { ok, status: resp.status, body: text };
}

export default {
  async scheduled(controller, env, ctx) {
    ctx.waitUntil(triggerGitHubWorkflow(env, `cron:${controller.cron}`));
  },

  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/health") {
      return Response.json({
        service: "macro-briefings-cron",
        schedule: "15 0 * * 1-5 & 45 0 * * 1-5 (Mon-Fri 08:15 / 08:45 Asia/Shanghai)",
        tokenConfigured: Boolean(env.GH_TOKEN),
      });
    }
    return new Response("macro-briefings-cron is active (Mon-Fri 08:15 CST). Use /health to inspect status.", {
      status: 200,
      headers: { "Content-Type": "text/plain; charset=utf-8" },
    });
  },
};
