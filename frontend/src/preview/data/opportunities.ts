import type { PipelineStage } from "@/preview/state/PreviewStateContext";

export const OPPORTUNITY_TABS = [
  "Scholarships",
  "Internships",
  "Jobs",
  "Hackathons & Competitions",
  "Open Source",
  "Research & Fellowships",
  "Events",
] as const;

export type OpportunityTab = (typeof OPPORTUNITY_TABS)[number];

export const PIPELINE_STAGES: PipelineStage[] = ["Saved", "Preparing", "Applied", "Shortlisted"];

export interface OpportunityCardItem {
  id: string;
  tab: OpportunityTab;
  title: string;
  organization: string;
  deadline: string;
  fundingNote: string;
  eligibility: { label: string; met: boolean }[];
  whyYouMatch: string;
  prepareSteps: string[];
  exploreLabel: string;
  exploreUrl: string;
}

export const DEADLINE_CALENDAR_STRIP = [
  { id: "cal-1", dateLabel: "In 5 days", title: "Junior Data Analytics Summer Intern", tab: "Internships" as OpportunityTab },
  { id: "cal-2", dateLabel: "18 Jan", title: "Urban Data Visualization Sprint", tab: "Hackathons & Competitions" as OpportunityTab },
  { id: "cal-3", dateLabel: "04 Feb", title: "Civic Analytics Fellowship", tab: "Research & Fellowships" as OpportunityTab },
  { id: "cal-4", dateLabel: "12 Mar", title: "Open Tooling Summer Cohort", tab: "Open Source" as OpportunityTab },
  { id: "cal-5", dateLabel: "25 Mar", title: "Postgraduate Quantitative Track", tab: "Scholarships" as OpportunityTab },
] as const;

export const OPPORTUNITY_ITEMS: OpportunityCardItem[] = [
  // 1. Scholarships (2)
  {
    id: "opp-sch-1",
    tab: "Scholarships",
    title: "Postgraduate Quantitative Analytics Track",
    organization: "Global Merit Study Foundation (sample)",
    deadline: "25 Mar",
    fundingNote: "Full tuition & living stipend coverage",
    eligibility: [
      { label: "Undergraduate STEM enrollment", met: true },
      { label: "Two documented analytical projects", met: false },
    ],
    whyYouMatch: "Matched to your profile: builds directly on your B.Sc. Computer Science coursework and data projects.",
    prepareSteps: ["Complete Week 4 Supply Chain project", "Collect academic recommendation"],
    exploreLabel: "Explore Chevening",
    exploreUrl: "https://www.chevening.org",
  },
  {
    id: "opp-sch-2",
    tab: "Scholarships",
    title: "European Applied Informatics Study Grant",
    organization: "Academic Exchange Board (sample)",
    deadline: "14 Apr",
    fundingNote: "Monthly living allowance + travel grant",
    eligibility: [
      { label: "3rd year undergraduate standing", met: true },
      { label: "Verified SQL & Python assessment track", met: false },
    ],
    whyYouMatch: "Fits quantitative data science master's preparation right after your 3rd year.",
    prepareSteps: ["Finish timed SQL verification task", "Draft concise study motivation note"],
    exploreLabel: "Explore DAAD",
    exploreUrl: "https://www.daad.de/en/",
  },

  // 2. Internships (3)
  {
    id: "opp-int-1",
    tab: "Internships",
    title: "Junior Data Analytics Summer Intern",
    organization: "Meridian Logistics Labs (sample)",
    deadline: "In 5 days",
    fundingNote: "Paid 12-week summer internship stipend",
    eligibility: [
      { label: "Excel PivotTables & CSV cleaning", met: true },
      { label: "SQL join & anti-join verification check", met: false },
    ],
    whyYouMatch: "Matched to your profile: day-to-day tasks match your Supply Chain Returns reconciliation work.",
    prepareSteps: ["Run Orders With No Return Event in Practice", "Practise 1 project walkthrough answer"],
    exploreLabel: "Explore Internshala",
    exploreUrl: "https://internshala.com",
  },
  {
    id: "opp-int-2",
    tab: "Internships",
    title: "BI & Reporting Analyst Trainee",
    organization: "Kaveri Retail Systems (sample)",
    deadline: "28 Jan",
    fundingNote: "Monthly internship stipend",
    eligibility: [
      { label: "SQL filtering & aggregations", met: true },
      { label: "Published KPI summary dashboard", met: false },
    ],
    whyYouMatch: "Directly leverages Power BI KPI modeling queued in Week 4 of your monthly project.",
    prepareSteps: ["Complete Week 3 window queries", "Export clean KPI storyboard"],
    exploreLabel: "Explore NCS Portal",
    exploreUrl: "https://www.ncs.gov.in",
  },
  {
    id: "opp-int-3",
    tab: "Internships",
    title: "Remote Data Operations Intern",
    organization: "CloudLedger Analytics (sample)",
    deadline: "09 Feb",
    fundingNote: "Remote monthly stipend",
    eligibility: [
      { label: "Git & clean Python scripts", met: true },
      { label: "Documented schema checks", met: false },
    ],
    whyYouMatch: "Rewards clean CSV ingestion checks and reproducible notebooks.",
    prepareSteps: ["Add missing-value checks in Week 2 repo"],
    exploreLabel: "Explore Remotive",
    exploreUrl: "https://remotive.com",
  },

  // 3. Jobs (2)
  {
    id: "opp-job-1",
    tab: "Jobs",
    title: "Graduate Trainee — Business Data Analyst",
    organization: "Vindhya Commerce Group (sample)",
    deadline: "Rolling 2027 intake",
    fundingNote: "Full-time entry-level analyst compensation",
    eligibility: [
      { label: "Final-year Data Analyst track", met: true },
      { label: "SQL verified + demonstrated project", met: false },
    ],
    whyYouMatch: "Matched to your target graduation path and operational reporting strengths.",
    prepareSteps: ["Complete SQL verification assessment", "Polish Career Passport sections"],
    exploreLabel: "Explore NCS Jobs",
    exploreUrl: "https://www.ncs.gov.in",
  },
  {
    id: "opp-job-2",
    tab: "Jobs",
    title: "Junior SQL & Reporting Associate",
    organization: "NorthStar Operations Tech (sample)",
    deadline: "30 Mar",
    fundingNote: "Entry-level graduate role",
    eligibility: [
      { label: "Excel & SQL join accuracy", met: true },
      { label: "Interview explanation practice", met: false },
    ],
    whyYouMatch: "Focuses heavily on clean joins and explaining metric discrepancies.",
    prepareSteps: ["Complete one Video Interview run"],
    exploreLabel: "Explore Remotive Jobs",
    exploreUrl: "https://remotive.com",
  },

  // 4. Hackathons & Competitions (3)
  {
    id: "opp-hack-1",
    tab: "Hackathons & Competitions",
    title: "Urban Data Visualization Sprint",
    organization: "Civic Builders Collective (sample)",
    deadline: "18 Jan",
    fundingNote: "Student cash awards & mentorship prizes",
    eligibility: [
      { label: "pandas data wrangling", met: true },
      { label: "3-minute narrative demo", met: false },
    ],
    whyYouMatch: "Ideal weekend project to showcase public dataset cleaning and Power BI storytelling.",
    prepareSteps: ["Pick public mobility dataset", "Prepare 3 clean KPI slides"],
    exploreLabel: "Explore Devpost",
    exploreUrl: "https://devpost.com/hackathons",
  },
  {
    id: "opp-hack-2",
    tab: "Hackathons & Competitions",
    title: "Tabular Retail Demand Prediction Challenge",
    organization: "Open Analytics Sandbox (sample)",
    deadline: "22 Feb",
    fundingNote: "Open leaderboard recognition",
    eligibility: [
      { label: "Time-series GroupBy aggregations", met: true },
      { label: "Leakage-free split checklist", met: false },
    ],
    whyYouMatch: "Applies window functions and date slicing directly to retail sales behavior.",
    prepareSteps: ["Review LAG/LEAD examples in Learn"],
    exploreLabel: "Explore Kaggle Competitions",
    exploreUrl: "https://www.kaggle.com/competitions/",
  },
  {
    id: "opp-hack-3",
    tab: "Hackathons & Competitions",
    title: "Campus SQL Query Optimization Round",
    organization: "Collegiate Data Guild (sample)",
    deadline: "02 Feb",
    fundingNote: "Merit certificates (free entry)",
    eligibility: [
      { label: "JOIN and GROUP BY speed", met: true },
      { label: "Window ranking edge cases", met: false },
    ],
    whyYouMatch: "Sharpens SQL timing under low pressure before placement tests.",
    prepareSteps: ["Practise 3 PGExercises queries"],
    exploreLabel: "Explore HackerRank Contests",
    exploreUrl: "https://www.hackerrank.com/contests",
  },

  // 5. Open Source (2)
  {
    id: "opp-oss-1",
    tab: "Open Source",
    title: "Python Data Tooling Mentorship Cohort",
    organization: "Open Analytics Maintainers (sample)",
    deadline: "12 Mar",
    fundingNote: "Global open-source mentorship stipend tiers",
    eligibility: [
      { label: "Python & Git basics", met: true },
      { label: "1 merged starter pull request", met: false },
    ],
    whyYouMatch: "Matched to your Python & reproducible data workflow goals.",
    prepareSteps: ["Browse beginner issues in Projects", "Open clean documentation or test PR"],
    exploreLabel: "Explore Google Summer of Code",
    exploreUrl: "https://summerofcode.withgoogle.com",
  },
  {
    id: "opp-oss-2",
    tab: "Open Source",
    title: "Inclusive Open-Source Data Docs Internship",
    organization: "Community Tooling Fellowship (sample)",
    deadline: "20 Feb",
    fundingNote: "Paid remote contribution internship",
    eligibility: [
      { label: "Markdown & notebook clarity", met: true },
      { label: "Logged first issue contribution", met: false },
    ],
    whyYouMatch: "Strong fit for translating analysis checks into clear contributor guides.",
    prepareSteps: ["Follow the 5-step contributor guide"],
    exploreLabel: "Explore Outreachy",
    exploreUrl: "https://www.outreachy.org",
  },

  // 6. Research & Fellowships (2)
  {
    id: "opp-res-1",
    tab: "Research & Fellowships",
    title: "Civic Analytics & Governance Fellowship",
    organization: "Public Data Policy Lab (sample)",
    deadline: "04 Feb",
    fundingNote: "10-week paid research stipend",
    eligibility: [
      { label: "Survey dataset SQL cleanup", met: true },
      { label: "Written policy brief summary", met: false },
    ],
    whyYouMatch: "Highlights disciplined data hygiene over black-box modeling.",
    prepareSteps: ["Audit null patterns in sample public tables"],
    exploreLabel: "Explore Fulbright Programs",
    exploreUrl: "https://www.fulbrightonline.org",
  },
  {
    id: "opp-res-2",
    tab: "Research & Fellowships",
    title: "Empirical Economic Dataset Replication",
    organization: "University Open Research Group (sample)",
    deadline: "15 Mar",
    fundingNote: "Research assistant credit + lab stipend",
    eligibility: [
      { label: "Reproducible Python notebook hygiene", met: true },
      { label: "Baseline paper replication notes", met: false },
    ],
    whyYouMatch: "Turns structured pandas analysis into documented academic evidence.",
    prepareSteps: ["Read baseline dataset schemas on arXiv"],
    exploreLabel: "Explore arXiv",
    exploreUrl: "https://arxiv.org",
  },

  // 7. Events (2)
  {
    id: "opp-ev-1",
    tab: "Events",
    title: "Practical Python Analytics Workshop",
    organization: "Regional Data Practitioners Forum (sample)",
    deadline: "27 Feb",
    fundingNote: "Student grant waivers available",
    eligibility: [
      { label: "Active student registration", met: true },
      { label: "Short 150-word project summary", met: false },
    ],
    whyYouMatch: "Opportunity to share learnings from your Supply Chain Returns cleanup.",
    prepareSteps: ["Draft 3 bullet findings from Week 2"],
    exploreLabel: "Explore PyData",
    exploreUrl: "https://pydata.org",
  },
  {
    id: "opp-ev-2",
    tab: "Events",
    title: "Open Scientific Computing & Tools Conference",
    organization: "Open Analytics Meetup (sample)",
    deadline: "05 Apr",
    fundingNote: "Student financial aid track available",
    eligibility: [
      { label: "Python data fundamentals", met: true },
      { label: "Early financial-aid essay", met: false },
    ],
    whyYouMatch: "Connects students with pandas and open-data maintainers.",
    prepareSteps: ["Outline learning takeaways you want from sessions"],
    exploreLabel: "Explore PyCon US",
    exploreUrl: "https://us.pycon.org",
  },
];
