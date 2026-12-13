export default async (request) => {
  if (request.method !== "POST") return new Response("Method not allowed", { status: 405 });
  const token = process.env.GITHUB_DISPATCH_TOKEN;
  const repository = process.env.GITHUB_REPOSITORY || "JinguHoon/LeagueofLegendsAnalysist";
  if (!token) return Response.json({ error: "갱신 서버 설정이 아직 완료되지 않았어요." }, { status: 503 });
  const response = await fetch("https://api.github.com/repos/" + repository + "/actions/workflows/refresh.yml/dispatches", {
    method: "POST",
    headers: { Authorization: "Bearer " + token, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" },
    body: JSON.stringify({ ref: "main" })
  });
  if (!response.ok) return Response.json({ error: "전적 조회 작업을 시작하지 못했어요. 관리자 설정을 확인해 주세요." }, { status: 502 });
  return Response.json({ ok: true }, { status: 202 });
};
