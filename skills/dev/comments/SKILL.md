---
name: comments
description: Use when the user asks to pull, fetch or triage PR or Copilot review comments on a branch or pull request.
model: sonnet
---

# comments

Pull every review finding on a pull request, give each a verdict, then fix only what the user picks. Read-only on GitHub: replies and thread resolution stay with the user.

## Steps

1. **Find the PR.** `gh pr view --json number,url,headRefName,baseRefName` for the current branch, or the number the user gave. Done when the PR number is known. No PR for the branch: say so and stop.
2. **Pull the findings from all three places.** Done when you have stated a count for each:
   - Unresolved inline threads:
     ```bash
     gh api graphql -F o=<owner> -F r=<repo> -F n=<number> -f query='
       query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){
         reviewThreads(first:100){nodes{isResolved isOutdated path line
           comments(first:20){nodes{author{login} body}}}}}}}'
     ```
   - Review bodies: `gh api repos/<owner>/<repo>/pulls/<number>/reviews`. Copilot lists findings in its overview body that have no inline thread; split that body into separate findings.
   - Conversation comments: `gh pr view <number> --json comments`.
3. **Judge each finding against the code as it is now.** Open the file at the line before deciding. For a finding you doubt, apply `superpowers:receiving-code-review`. Done when every finding has one verdict and a one-line reason:
   - **must fix**: a bug, a broken contract, a security problem, or a rule the repo documents.
   - **should fix**: a clear improvement with low risk.
   - **ignore**: wrong, already fixed, outside this PR, or taste.

   The reason states the finding's evidence. A fix the reviewer proposes is a separate claim. Before naming it in the reason, check it against the framework's constraints and the repo's convention: when many existing files already do the flagged thing, find out why first. A suggested fix you have not checked is labelled `inferred`.
4. **Show the triage and stop.** A table: `# | verdict | file:line | finding | reason`, must fix first. Then wait for the user's pick ("fix 1,3", "fix all must").
5. **Fix the picked items only.** Run the repo's own checks (from `package.json` scripts or CI config). Done when each picked item is reported with its proof (test output or the changed line), and unpicked items are untouched. Then offer `/gcm`.
