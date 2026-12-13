# 친구들 게임 브리핑

협곡 솔로랭크와 전략적 팀 전투(TFT) 랭크를 한 화면에서 보는 공개 대시보드입니다. 상단의 `전체 전적 갱신` 버튼은 두 게임의 수집 작업을 함께 요청합니다. GitHub Actions는 매시간도 자동 실행합니다.

## 구성

- `site/index.html`: 대시보드, 게임 전환, 전체 갱신 버튼
- `site/data.json`, `site/tft-data.json`: 공개 전적 데이터 스냅샷
- `lol_check.py`, `tft_check.py`: OP.GG 조회기
- `.github/workflows/refresh.yml`: 시간별·수동 수집 후 JSON 커밋
- `netlify/functions/refresh.mjs`: 비밀 토큰을 안전하게 보관하면서 GitHub Actions 실행 요청
- `netlify.toml`: Netlify 사이트/서버 함수 설정

## 공개 페이지에서 버튼을 작동시키는 배포 순서

1. 모든 파일을 `JinguHoon/LeagueofLegendsAnalysist` 저장소의 `main` 브랜치에 올립니다.
2. Netlify 프로젝트 `stellar-muffin-fcf99b`의 배포 설정에서 저장소를 연결합니다. Publish directory는 `site`, Build command는 비워 둡니다. 저장소 루트의 `netlify.toml`이 서버 함수 디렉터리를 지정합니다.
3. GitHub에서 이 저장소만 접근하도록 제한한 Fine-grained personal access token을 만들고 `Actions: Read and write` 권한을 줍니다.
4. Netlify의 환경 변수에 `GITHUB_DISPATCH_TOKEN`으로 토큰을 저장합니다. `GITHUB_REPOSITORY` 값은 `JinguHoon/LeagueofLegendsAnalysist`로 둡니다. 저장 후 Netlify에서 재배포합니다.
5. 배포가 끝나면 페이지 상단 버튼을 누릅니다. 버튼이 수집을 요청하고 두 JSON 파일이 모두 새로 바뀌면 화면을 갱신합니다.

토큰은 HTML이나 브라우저에 넣지 않습니다. 설정이 빠져 있으면 버튼에 설정 오류가 표시됩니다. Netlify가 GitHub 저장소를 배포하도록 연결되면 새 JSON 커밋을 사이트에 자동 반영합니다.

## 로컬 실행

Python 3.9 이상에서 저장소 루트에서 실행합니다.

```powershell
python lol_check.py
python tft_check.py
python -m http.server 8765 --directory site
```

브라우저에서 `http://localhost:8765`를 엽니다. 로컬 정적 서버에는 Netlify Function이 없으므로 갱신 버튼은 사용할 수 없습니다.

## 참고

- 데이터는 OP.GG 프로필 페이지를 읽습니다. 사이트 구조가 바뀌면 수집기가 수정될 수 있습니다.
- 공개 저장소와 페이지에는 게임 계정 Riot ID 및 공개 전적이 표시됩니다.
- GitHub Actions 로그에서 각 수집의 성공/실패를 확인할 수 있습니다.
