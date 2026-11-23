# Start the code review agent project

Unzip the archive. In the extracted directory run:

    git clone code-review-agent.bundle code-review-agent
    git clone feature-lab.bundle feature-lab
    cd code-review-agent
    python3 -m unittest discover -s tests -v
    python3 review.py --repo ../feature-lab --base main --head origin/case-a

Read docs/exercise.md in code-review-agent before opening docs/answer-key.md.
Each clone has its own history. The fixture branches are visible with git branch -r.
The origin in each clone points to the local bundle. When you choose a hosting service, add a separate remote for hosting; retain the fixture refs when publishing. The CI workflow is provided for the tool repository.
