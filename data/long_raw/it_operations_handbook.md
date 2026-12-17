# IT Operations Handbook

## Backups
Reliable backups protect the company from data loss. Databases are copied to a separate region so one outage cannot affect both copies. Restore tests are run every quarter to prove the copies are usable. Engineers must never store backups on personal drives. Production databases are backed up every 6 hours.

## Log retention
Logs help engineers investigate incidents and prove compliance. Sensitive fields such as passwords are masked before logs are written. Access to raw logs is limited to the platform team. Older logs are archived to cheaper storage. Application logs are kept for 400 days before deletion.

## Access reviews
Access rights tend to pile up as people change roles. To control this, managers review who can reach which systems. Any access that is no longer needed is removed the same day. Review results are stored for auditors. Access reviews take place every 90 days.

## Load testing
Before a major launch the team checks how the system behaves under heavy traffic. Test scripts simulate realistic user journeys instead of simple page loads. Results are compared with the previous release to spot regressions. Tests run in a staging environment that mirrors production. The system must sustain 5200 requests per second without errors.

## Laptop replacement
Company laptops are replaced on a fixed cycle to keep performance and security current. Old devices are wiped and either recycled or donated. Employees can request an early replacement for hardware faults. IT keeps a spare pool for emergencies. Standard laptops are replaced after 42 months.

## Vendor service levels
External tools used by engineering must meet service standards. Procurement reviews the contract and the security team reviews the data handling. A named owner is responsible for the vendor relationship. Outages are tracked and reported monthly. Critical vendors must respond to a severity one ticket within 22 minutes.