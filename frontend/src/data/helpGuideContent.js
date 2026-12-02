// User Guide content - one entry per topic, shown by pages/Help.vue in this
// order. `html` is static markup written here (never user input), inserted
// with v-html for simple formatting. Each <h3> becomes an entry in the
// article's "On this page" rail. `adminOnly` topics show only to coordinators
// and administrators. An optional `image` (imported from
// src/assets/user-guide/) shows as a screenshot above the text.

import aboutImage from '@/assets/user-guide/about.png'
import gettingStartedImage from '@/assets/user-guide/getting-started.png'
import homeImage from '@/assets/user-guide/home.png'
import recordsImage from '@/assets/user-guide/records.png'
import householdsImage from '@/assets/user-guide/households.png'
import searchImage from '@/assets/user-guide/search.png'
import worklistImage from '@/assets/user-guide/worklist.png'
import dashboardImage from '@/assets/user-guide/dashboard.png'
import offlineImage from '@/assets/user-guide/offline.png'
import supportImage from '@/assets/user-guide/support.png'
import aiAssistantImage from '@/assets/user-guide/ai-assistant.png'
import entitlementsImage from '@/assets/user-guide/entitlements.png'
import adminSetupImage from '@/assets/user-guide/admin-setup.png'
import adminPeopleImage from '@/assets/user-guide/admin-people.png'
import adminAiImage from '@/assets/user-guide/admin-ai.png'

export const GUIDE_SECTIONS = [
  {
    id: 'about',
    image: aboutImage,
    title: 'About Janadhikara',
    icon: 'book-open',
    summary: 'What the app is for and who uses it.',
    html: `
      <p><strong>Janadhikara</strong> is where field teams record, review and track programme data: settlements, households and individuals, with tasks, a dashboard and support in one place.</p>
      <h3>What you can do here</h3>
      <ul>
        <li><strong>Collect data</strong> - add and edit settlement, household and individual records, on a phone or a computer.</li>
        <li><strong>Work without signal</strong> - save on your device and upload later.</li>
        <li><strong>Track work</strong> - see your tasks in the Worklist and the numbers on the Dashboard.</li>
        <li><strong>Get help</strong> - raise a request and follow it until it is closed.</li>
      </ul>
      <h3>What you see depends on your role</h3>
      <p>Two people can open the same app and see different tiles. If a tile or button you expect is missing, your role does not include it yet. Ask a coordinator; it is not a fault.</p>
      <h3>How this guide is organised</h3>
      <p>Each topic covers one part of the app. Use <strong>On this page</strong> to jump within a topic, and the arrows or dots at the bottom to move between topics.</p>
    `,
  },
  {
    id: 'getting-started',
    image: gettingStartedImage,
    title: 'Signing in',
    icon: 'log-in',
    summary: 'Sign in, reset a password, install on a phone.',
    html: `
      <p>Sign in with the email and password your coordinator gave you. If your organisation uses a provider such as Google, use the matching <strong>Continue with</strong> button. Signing in always opens the Home page.</p>
      <h3>Forgot your password</h3>
      <p>Use the <strong>Forgot password?</strong> link on the sign-in screen. A reset link is sent to your email.</p>
      <h3>Install on your phone</h3>
      <ul>
        <li><strong>Android (Chrome)</strong> - accept the offer to install, or choose Install app from the browser menu.</li>
        <li><strong>iPhone</strong> - open the Share menu and choose Add to Home Screen.</li>
      </ul>
      <h3>Your account menu</h3>
      <p>The round picture at the right end of the top bar opens Settings, Switch to Desk, Refresh, Clear site data, Help and Logout.</p>
    `,
  },
  {
    id: 'home',
    image: homeImage,
    title: 'Home page',
    icon: 'layout-grid',
    summary: 'Announcements and your groups of tiles.',
    html: `
      <p>Home shows announcements from your coordinators, then your tiles in groups such as Administration, Dashboard &amp; Reports, Base Line and Help &amp; Support.</p>
      <h3>Opening a tile</h3>
      <ul>
        <li>Tap a tile to open that record type or page.</li>
        <li>Some groups open with a sidebar listing their record types.</li>
        <li>On a phone, Worklist and Sync Data are in the bottom menu rather than on Home.</li>
      </ul>
      <h3>Announcements</h3>
      <p>An announcement with a Dismiss button will not show again for you once dismissed.</p>
      <h3>Finding your way back</h3>
      <p>The trail at the top of every page (for example Home / Base Line / Household Profile) is made of links. Click any part to go back to it.</p>
    `,
  },
  {
    id: 'records',
    image: recordsImage,
    title: 'Viewing and editing records',
    icon: 'file-text',
    summary: 'Lists, search, filters and forms.',
    html: `
      <p>Opening a tile shows a list of its records. Tap a row to open it, or <strong>New</strong> to create one.</p>
      <h3>Searching, filtering and sorting</h3>
      <ul>
        <li>The search box matches a record's own fields and the rows inside its tables, so a person's name can find the household that lists them.</li>
        <li>Use <strong>Filter</strong> and <strong>Sort</strong> to narrow and order the list, and <strong>Columns</strong> to choose what shows on a computer.</li>
      </ul>
      <h3>Filling in a form</h3>
      <ul>
        <li>Required fields are checked only when you save, so you can leave them for later while editing.</li>
        <li>A dropdown can be cleared back to Select option until you save.</li>
        <li>Tables inside a form, such as a household's members, have their own Search rows box once they have more than one row.</li>
        <li>Fields such as age and names only accept sensible characters, so a wrong entry cannot be typed.</li>
      </ul>
      <h3>Photos, documents and locations</h3>
      <ul>
        <li>On a phone, attaching opens the camera. On a computer you can use a webcam, a file, or a pasted link.</li>
        <li>Location fields open a map. Tap to drop a pin, or draw an area; the address fills in for you.</li>
      </ul>
      <h3>Unsaved drafts</h3>
      <p>If you leave a form unfinished, the app keeps a draft and offers to restore it next time. Choose Discard to start fresh.</p>
    `,
  },
  {
    id: 'households',
    image: householdsImage,
    title: 'Households and members',
    icon: 'users',
    summary: 'Family members, roster and individual profiles.',
    html: `
      <p>A household lists its members in a table. Each member can have their own Individual Profile.</p>
      <h3>Adding members</h3>
      <ul>
        <li>Add a row for each person and fill in the basic details: name, date of birth, age and sex.</li>
        <li>Individual ID is filled in by the app once the person's Individual Profile is created. You cannot type it.</li>
      </ul>
      <h3>Family members strip</h3>
      <p>When you open a household again, a Family members strip shows how many members are enrolled, and lists those still waiting. Choose <strong>Add profile</strong> against a name to create their Individual Profile.</p>
    `,
  },
  {
    id: 'search',
    image: searchImage,
    title: 'Quick search',
    icon: 'search',
    summary: 'Jump anywhere with Ctrl+K.',
    html: `
      <p>Press <strong>Ctrl+K</strong> (Cmd+K on a Mac), or tap the search icon, to open quick search from anywhere.</p>
      <h3>What it can do</h3>
      <ul>
        <li>Jump to a module or page.</li>
        <li>Start a new record.</li>
        <li>Find a record by name. It only searches what you are allowed to see.</li>
      </ul>
    `,
  },
  {
    id: 'worklist',
    image: worklistImage,
    title: 'Worklist',
    icon: 'check-square',
    summary: 'Your tasks, in a list or a calendar.',
    html: `
      <p>Worklist is your list of tasks: things assigned to you, or to someone whose worklist you may view.</p>
      <h3>Views</h3>
      <ul>
        <li>Switch between a <strong>list</strong> and a <strong>calendar</strong>.</li>
        <li>Filter and search like any other list.</li>
      </ul>
      <h3>Tasks on a record</h3>
      <p>Tasks created from a record also appear on that record, so you can see what is pending without leaving it.</p>
    `,
  },
  {
    id: 'dashboard',
    image: dashboardImage,
    title: 'Dashboard',
    icon: 'layout-dashboard',
    summary: 'Numbers and charts, down to the records.',
    html: `
      <p>Dashboard shows the numbers and charts behind the households and individuals recorded so far.</p>
      <h3>Narrowing the view</h3>
      <p>Use the filters at the top to limit the numbers, for example to one settlement.</p>
      <h3>Going into the detail</h3>
      <p>Tap a number or a chart segment to see the exact records behind it.</p>
    `,
  },
  {
    id: 'offline',
    image: offlineImage,
    title: 'Working offline',
    icon: 'cloud-off',
    summary: 'Save without signal and upload later.',
    html: `
      <p>Janadhikara keeps working without a signal.</p>
      <h3>What stays available</h3>
      <p>Anything you have already opened, such as a list or a record, opens again with no connection.</p>
      <h3>Saving without a connection</h3>
      <ul>
        <li>If you save with no signal, choose <strong>Save offline</strong>. The record waits on your device.</li>
        <li>Open <strong>Sync Data</strong> to see what is waiting and upload it once you are back online.</li>
        <li>Sync Data can also download a copy of your records in advance, for a place you know has no signal.</li>
      </ul>
      <h3>The connection dot</h3>
      <p>A small dot near the top shows your connection: green is online, amber is slow, red is offline.</p>
    `,
  },
  {
    id: 'support',
    image: supportImage,
    title: 'Support requests',
    icon: 'life-buoy',
    summary: 'Raise an issue and follow it to closure.',
    html: `
      <p>Open <strong>Support</strong> from Home to raise a request or see the ones you have raised.</p>
      <h3>Raising a request</h3>
      <ul>
        <li>Choose <strong>New</strong>, give a short subject, describe the problem and attach a screenshot if it helps.</li>
        <li>You get a reference number. Keep it when you follow up.</li>
      </ul>
      <h3>Following it</h3>
      <p>Open a request to read replies and add your own. The status moves from Open to Resolved and Closed, and the Respond by column shows when an answer is due.</p>
    `,
  },
  {
    id: 'entitlements',
    image: entitlementsImage,
    title: 'Schemes you can apply for',
    icon: 'gift',
    summary: 'Who is eligible for which scheme.',
    html: `
      <p>On a person's or household's form, the <strong>Schemes</strong> box lists the government schemes they may be able to get, worked out from the baseline answers already saved.</p>
      <h3>What the box shows</h3>
      <ul>
        <li><strong>Can apply</strong> - every rule of the scheme is met.</li>
        <li><strong>Needs more answers</strong> - nothing rules the person out, but some questions are not answered yet. The box lists what to ask the family.</li>
        <li><strong>Not eligible</strong> - a rule is not met. Open the scheme to see which.</li>
      </ul>
      <p>A number field left at 0 counts as not answered yet.</p>
      <h3>Applying</h3>
      <p>Choose <strong>Apply</strong> to start an application. Open it to record the reference number and move it through Documents ready, Applied, Approved or Rejected, and Benefit received. The scheme shows its progress on the person's form.</p>
      <h3>After changing an answer</h3>
      <p>Save the form, then choose <strong>Check again</strong>. The lists also refresh by themselves after a save and every night.</p>
    `,
  },
  {
    id: 'ai-assistant',
    image: aiAssistantImage,
    title: 'AI Assistant',
    icon: 'sparkles',
    summary: 'Ask in plain language.',
    html: `
      <p>If your coordinator has turned it on, an assistant button (named Nila here) is available at the bottom of the sidebar.</p>
      <h3>What to ask</h3>
      <p>Ask it to find a record, summarise counts, or create or update a record. It can take you straight to the right page.</p>
      <h3>What it can reach</h3>
      <p>It sees and changes only what you are allowed to, and only the record types your administrator has approved for it, so it may know less than the whole app.</p>
    `,
  },
  {
    id: 'admin-setup',
    image: adminSetupImage,
    title: 'Workspace setup',
    icon: 'settings',
    adminOnly: true,
    summary: 'Branding, Home groups, announcements.',
    html: `
      <p>Open <strong>Settings</strong> from the account menu or the sidebar to set up the workspace.</p>
      <h3>What you can configure</h3>
      <ul>
        <li><strong>App Setting</strong> - app name, logo, accent colour, sign-in text and the AI Assistant.</li>
        <li><strong>App Module Group</strong> - the groups on Home: their name, order, icon, which record types and pages each holds, whether a group opens with a sidebar, and which roles see the group and each item. No roles listed means everyone.</li>
        <li><strong>Announcement</strong> - a Home banner for everyone, chosen roles or chosen users, with an optional date window and a Dismiss button.</li>
        <li><strong>Validation Status</strong> - the statuses on survey records, each restrictable to roles.</li>
      </ul>
      <h3>Renaming a group</h3>
      <p>Open the group and use Rename. Items stay as they are.</p>
    `,
  },
  {
    id: 'admin-schemes',
    title: 'Adding schemes',
    icon: 'gift',
    adminOnly: true,
    summary: 'Write a scheme and its eligibility rules.',
    html: `
      <p>Open <strong>Entitlement Schemes</strong> in Administration and choose New.</p>
      <h3>Describe the scheme</h3>
      <p>Give its name, department, whether each person or each household is checked, the benefit, how to apply, an official link and the dates it is open. Leave City empty for every city, or name the city for a scheme with city-specific rules.</p>
      <h3>Write the rules</h3>
      <ul>
        <li>Each rule picks a record type (the individual, household or settlement form), a question, a condition and a value.</li>
        <li>Rules with the <strong>same group number</strong> must all be met. Add a rule in a <strong>new group</strong> for another way to qualify.</li>
        <li>Example: group 1 is Age 60 or above; group 2 is Disability = Yes and Income below 5000.</li>
      </ul>
      <h3>Documents</h3>
      <p>List the documents the family needs, so the worker can check them before applying.</p>
      <h3>After saving</h3>
      <p>Everyone is checked against the scheme in the background. The Eligible Schemes list under Base Line shows the results across all people.</p>
    `,
  },
  {
    id: 'admin-people',
    image: adminPeopleImage,
    title: 'Organisations and workers',
    icon: 'building-2',
    adminOnly: true,
    summary: 'Partners and their sign-in accounts.',
    html: `
      <p><strong>Partner Details</strong> holds each partner organisation.</p>
      <h3>Adding workers</h3>
      <p>Add a worker in the Employees table of the partner. Giving them an email address creates their sign-in account if one does not exist yet.</p>
    `,
  },
  {
    id: 'admin-ai',
    image: adminAiImage,
    title: 'AI data access',
    icon: 'shield',
    adminOnly: true,
    summary: 'Which records the assistant may reach.',
    html: `
      <p>Every record type starts with its AI Data Policy switched off, so the assistant cannot read or change it until an administrator reviews and enables it.</p>
      <h3>Enabling a record type</h3>
      <p>Enable only what you want the assistant to reach, field by field if needed.</p>
    `,
  },
]
