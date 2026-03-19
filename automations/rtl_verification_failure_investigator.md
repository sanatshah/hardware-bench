1. From the webhook notion task get the task intent, and the parent ID
2. Use the specified prompt from /bin/investigator-prompt. The documentationLink has the path in the repo where the outputs are saved
3. Grab the specified investigator-prompt passed from the webhook intent and use that prompt to investigate the artifacts and what went wrong. 
4. If you find a hypothesis add a comment into the parentNotionTask for what you found in the format [InvestigatorType] "Analysis". If you think you found the issue in your IP module prefact it with "Potential Issue Found!" with two new lines and the the rest of the content.
5. Update this child task agent state to "Idle" when you are done.
6. Check if all other child tasks are done for this parent, if its update the parent task status to "Attempting Fix"