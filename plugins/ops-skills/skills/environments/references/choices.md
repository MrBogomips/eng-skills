# The seven choices

What to ask before choosing. The `choices` check accepts these options, `other` when `product` names it, and `open`.

| Key | Options | Ask first |
|---|---|---|
| `environments` | `production-only`, `dev-production`, `dev-staging-production`, `ephemeral-per-change` | What has to be tried away from users, by whom, and on which data? An environment nobody uses is a cost; one that shares production's data is a risk. How is a release promoted from one to the next? |
| `configuration` | `secret-manager`, `environment-variables`, `configuration-service` | Who may read a production secret, who rotates it, and does the service pick up the new value without a release? A value that changes without a release needs a history of who changed it. |
| `hosting` | `cloud-containers`, `cloud-functions`, `cloud-machines`, `on-premises` | Who patches and who is called at night? How far is the peak from an ordinary day? What does it cost at rest? Where may the data live? |
| `iac` | `terraform`, `bicep`, `pulumi`, `cloudformation`, `none` | What does the team already use, and where does the state live? `none` is an answer for one machine, with the manual steps written down. |
| `deployment_units` | `single-unit`, `unit-per-module`, `unit-per-group-of-modules` | Which parts must scale, fail or be released apart, today? Without such a part, one unit. |
| `broker` | `cloud-managed`, `self-hosted`, `none` | What is lost if a message is? Does the managed product speak the protocol the code uses? Without a consumer of its own pace, `none`. |
| `gateway` | `none`, `api-gateway`, `backend-for-frontend` | How many clients, how different, and who else calls from outside? With one client and one service, `none`: the platform's own ingress ends TLS. |

Backup, restore and behaviour when a dependency fails are not among them: say in the reply that they are still to be
decided when nobody has.
