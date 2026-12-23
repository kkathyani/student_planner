
let subjects = savedSubjects || [];

let holidays = [];

let calendar;

// =========================
// USER-WISE STREAK
// =========================

let streakKey =
  currentUser + "_streakCount";

let lastDateKey =
  currentUser + "_lastCompletedDate";

let streakCount =

localStorage.getItem(streakKey)

? Number(
    localStorage.getItem(streakKey)
  )

: 0;

// =========================
// FETCH HOLIDAYS
// =========================

async function fetchHolidays() {

  const API_KEY =
    "fl2BrSnLNqbTOxpF1Xx2nuqOhyFQBDmC";

  const year =
    new Date().getFullYear();

  try {

    let response = await fetch(

      `https://calendarific.com/api/v2/holidays?api_key=${API_KEY}&country=IN&year=${year}&location=IN-AP`

    );

    let data = await response.json();

    holidays =
      data.response.holidays.map(
        holiday => ({

          date:
            holiday.date.iso.split("T")[0],

          name:
            holiday.name
        })
      );

  }

  catch(error) {

    console.log(error);

  }
}

// =========================
// PAGE LOAD
// =========================

document.addEventListener(
  "DOMContentLoaded",
  function () {

    fetchHolidays();

    let tomorrow = new Date();

    tomorrow.setDate(
      tomorrow.getDate() + 1
    );

    let minDate =
      tomorrow
        .toISOString()
        .split("T")[0];

    document
      .getElementById("deadline")
      .setAttribute("min", minDate);

    const calendarEl =
      document.getElementById(
        "calendar"
      );

    calendar =
      new FullCalendar.Calendar(
        calendarEl,
        {
          initialView:
            "dayGridMonth",

          height: 650
        }
      );

    calendar.render();
    if (

  Notification.permission === "granted"

) {

  missedTasks.forEach(task => {

    new Notification(

      "⚠ Missed Study Task",

      {

        body:

        `${task[0]} - ${task[1]}
Scheduled on ${task[2]}`

      }

    );

  });

}
  
    savedPlans.forEach(plan => {

  calendar.addEvent({

    title:
      `${plan[0]} | ${plan[1]} | ${plan[3]} hrs`,

    start: plan[2],

    allDay: true

  });

});
    checkExamReminders();
    displaySubjects();
    updateAnalytics();

    updateStreakUI();

  }
);
if(reminderTime){

document.getElementById(
"reminderTime"
).value = reminderTime;

}
// =========================
// STREAK UI
// =========================

function updateStreakUI() {

  document.getElementById(
    "streakDisplay"
  ).innerText =

  `🔥 Study Streak: ${streakCount} Days`;
}

// =========================
// ADD SUBJECT
// =========================

function addSubject() {

  let subject =
    document
      .getElementById("subject")
      .value
      .trim();

  let deadline =
    document
      .getElementById("deadline")
      .value;

  let marks =
    document
      .getElementById("marks")
      .value;

  if (!subject) {

    alert("Enter Subject");

    return;
  }

  // Duplicate Subject

  let duplicateSubject =

  subjects.some(
    item =>

    item.subject.toLowerCase()
    ===
    subject.toLowerCase()
  );

  if (duplicateSubject) {

    alert(
      "❌ Subject already exists"
    );

    return;
  }

  // Future Date Only

  if (deadline) {

    let selectedDate =
      new Date(deadline);

    let today =
      new Date();

    selectedDate.setHours(0,0,0,0);

    today.setHours(0,0,0,0);

    if (selectedDate <= today) {

      alert(
        "❌ Exam date must be a future date"
      );

      return;
    }
  }

  // Duplicate Exam Date

  let duplicateDate =
    subjects.some(
      item => item.deadline === deadline
    );

  if (duplicateDate) {

    alert(
      "❌ Another subject already has this exam date"
    );

    return;
  }

  subjects.push({

    subject: subject,

    deadline: deadline,

    marks: marks || "-",

    topics: [

      {
        name: "Topic 1",
        completed: false
      },

      {
        name: "Topic 2",
        completed: false
      },

      {
        name: "Revision",
        completed: false
      }
    ]
  });

  fetch("/add_subject", {

    method: "POST",

    headers: {

      "Content-Type":
      "application/json"
    },

    body: JSON.stringify({

      subject: subject,

      deadline: deadline,

      marks: marks

    })

  });

  displaySubjects();
  updateAnalytics();

  document.getElementById(
    "subject"
  ).value = "";

  document.getElementById(
    "deadline"
  ).value = "";

  document.getElementById(
    "marks"
  ).value = "";
}

// =========================
// DISPLAY SUBJECTS
// =========================

function displaySubjects() {
console.log(subjects);
  let table =
    document.getElementById(
      "subjectTable"
    );

  table.innerHTML = "";

  subjects.forEach((item, index) => {

    let completedTopics =
      item.topics.filter(
        topic => topic.completed
      ).length;

    let progress =
      Math.round(

        (completedTopics /
        item.topics.length)

        * 100
      );

    let row = `

      <tr>

        <td>${item.subject}</td>

        <td>${item.deadline}</td>

        <td>${item.marks}</td>

        <td>

          <div class="progress-container">

            <div
              class="progress-bar"
              style="width:${progress}%"
            >

              ${progress}%

            </div>

          </div>

        </td>

        <td>

          ${item.topics.map((topic, topicIndex) => `

            <div class="topic-item">

  <input
    type="checkbox"

    ${topic.completed ? "checked" : ""}

    onchange="
    toggleTopic(
      ${index},
      ${topicIndex}
    )
    "
  >

  <span class="
    ${topic.completed ? 'completed' : ''}
  ">

    ${topic.name}

  </span>

</div>
          `).join("")}

        </td>
        <td>

<button
onclick="editSubject(${index})"
>

✏ Edit

</button>

</td>

      </tr>

    `;

    table.innerHTML += row;

  });

}

function updateAnalytics() {

  // Total subjects

  let totalSubjects =
    subjects.length;

  // Total topics

  let totalTopics = 0;

  // Completed topics

  let completedTopics = 0;

  subjects.forEach(item => {

    totalTopics +=
      item.topics.length;

    completedTopics +=

      item.topics.filter(
        topic => topic.completed
      ).length;

  });

  // Progress %

  let overallProgress =

    totalTopics > 0

    ?

    Math.round(
      (completedTopics / totalTopics)
      * 100
    )

    : 0;

  // Update UI

  document.getElementById(
    "totalSubjects"
  ).innerText = totalSubjects;

  document.getElementById(
    "completedTopics"
  ).innerText = completedTopics;

  document.getElementById(
    "overallProgress"
  ).innerText =

    overallProgress + "%";

  // =========================
  // CHART
  // =========================

  let labels = [];

  let progressData = [];

  subjects.forEach(item => {

    labels.push(item.subject);

    let completed =

      item.topics.filter(
        topic => topic.completed
      ).length;

    let progress =

      Math.round(

        (completed /
        item.topics.length)

        * 100
      );

    progressData.push(progress);

  });

  // Destroy old chart

  if (window.myChart) {

    window.myChart.destroy();

  }

  const ctx =

    document.getElementById(
      "progressChart"
    );

  window.myChart =

    new Chart(ctx, {

      type: "bar",

      data: {

        labels: labels,

        datasets: [{

          label:
            "Subject Progress %",

          data: progressData,

          borderWidth: 1

        }]
      },

      options: {

        responsive: true,

        scales: {

          y: {

            beginAtZero: true,

            max: 100

          }
        }
      }
    });

}

// =========================
// TOGGLE TOPIC
// =========================

function toggleTopic(
  subjectIndex,
  topicIndex
) {

  let topic =

  subjects[subjectIndex]
  .topics[topicIndex];

  topic.completed =
    !topic.completed;
  fetch("/update_topic", {

  method: "POST",

  headers: {

    "Content-Type":
      "application/json"

  },

  body: JSON.stringify({

    subject:
      subjects[subjectIndex].subject,

    topic_name:
      topic.name,

    completed:
      topic.completed ? 1 : 0

  })

});

  updateStreak();

  displaySubjects();
  updateAnalytics();
}

// =========================
// UPDATE STREAK
// =========================

function updateStreak() {

  let today =

    new Date()
    .toISOString()
    .split("T")[0];

  let lastDate =

    localStorage.getItem(
      lastDateKey
    );

  if (lastDate !== today) {

    streakCount++;

    localStorage.setItem(
      streakKey,
      streakCount
    );

    localStorage.setItem(
      lastDateKey,
      today
    );

  }

  updateStreakUI();

}

// =========================
// DARK MODE
// =========================


async function generatePlan() {

  console.log("Before Plan", subjects);

  calendar.removeAllEvents();

  let today = new Date();
  today.setHours(0, 0, 0, 0);

  let saveRequests = [];

  for (const item of subjects) {

    let deadline = item.deadline
      ? new Date(item.deadline + "T00:00:00")
      : new Date(today);

    let marks = (
      item.marks === "" ||
      item.marks === "-" ||
      item.marks == null
    )
      ? 50
      : Number(item.marks);

    let daysLeft = Math.ceil(
      (deadline - today) / (1000 * 60 * 60 * 24)
    );

    let priority = "Low";

    if (daysLeft <= 5 || marks < 40) {
      priority = "High";
    }
    else if (daysLeft <= 10 || marks < 70) {
      priority = "Medium";
    }

    // Weak subject notification

    let todayStr = today.toISOString().split("T")[0];

    let alertKey = currentUser + "_weak_" + item.subject;

    if (
      priority === "High" &&
      Notification.permission === "granted" &&
      localStorage.getItem(alertKey) !== todayStr
    ) {

      new Notification("⚠ Weak Subject Alert", {
        body: `${item.subject} needs extra focus`
      });

      localStorage.setItem(alertKey, todayStr);
    }

    let currentDate = new Date(today);

    let topics = [
      "Topic 1",
      "Topic 2",
      "Revision"
    ];

    let topicIndex = 0;

    while (currentDate <= deadline) {

      let dateStr = currentDate.toISOString().split("T")[0];

      let day = currentDate.toLocaleDateString(
        "en-US",
        { weekday: "long" }
      );

      // Skip Sundays

      if (day === "Sunday") {

        currentDate.setDate(currentDate.getDate() + 1);
        continue;

      }

      // Study hours

      let hours = 0;

      let holiday = holidays.find(
        h => h.date === dateStr
      );

      if (holiday) {
        hours = 1;
      }
      else if (day === "Saturday") {
        hours = 1.5;
      }
      else if (priority === "High") {
        hours = 4;
      }
      else if (priority === "Medium") {
        hours = 2;
      }
      else {
        hours = 1;
      }

      // Topic rotation

      let topic = topics[
        topicIndex % topics.length
      ];

      topicIndex++;

      // Add event to calendar

      calendar.addEvent({

        title: `${item.subject} | ${priority} | ${topic} | ${hours} hrs`,

        start: dateStr,

        allDay: true

      });

      // Save plan to database

      saveRequests.push(

        fetch("/save_plan", {

          method: "POST",

          headers: {
            "Content-Type": "application/json"
          },

          body: JSON.stringify({

            subject: item.subject,
            topic: topic,
            priority: priority,
            study_date: dateStr,
            hours: hours,
            completed: 0

          })

        }).then(async response => {

          let result = await response.json();

          if (!response.ok) {
            throw new Error(result.message || "Failed to save study plan");
          }

          return result;

        })

      );

      currentDate.setDate(
        currentDate.getDate() + 1
      );

    }

  }

  try {

    // Wait until ALL plans are saved

    await Promise.all(saveRequests);

    alert("✅ Study Plan Generated and Saved Successfully!");

    console.log("Study plan saved successfully");

  }

  catch(error) {

    console.error("Study plan saving error:", error);

    alert(
      "❌ Some study plans could not be saved. Please try again."
    );

  }

}

// =========================
// ENABLE NOTIFICATIONS
// =========================

function enableNotifications() {

  if (
    Notification.permission === "granted"
  ) {

    alert(
      "Notifications already enabled"
    );

  }

  else if (
    Notification.permission !== "denied"
  ) {

    Notification.requestPermission()
    .then(permission => {

      if (permission === "granted") {

        alert(
          "✅ Notifications Enabled"
        );

      }

    });

  }

}
// =========================
// EXAM REMINDERS
// =========================

function checkExamReminders() {

  let today = new Date();

  subjects.forEach(item => {

    if (!item.deadline)
      return;

    let examDate =
      new Date(item.deadline);

    let diffTime =

      examDate - today;

    let diffDays =

      Math.ceil(

        diffTime /

        (1000 * 60 * 60 * 24)

      );

    // Tomorrow reminder

    if (diffDays === 1) {

      if (
        Notification.permission === "granted"
      ) {

        new Notification(

          "📚 Exam Reminder",

          {

            body:
            `Tomorrow is ${item.subject} exam`

          }
        );

      }

    }

  });

}
function saveReminderPreference() {

  let choice =

    document.getElementById(
      "reminderTime"
    ).value;

  fetch("/save_reminder", {

    method: "POST",

    headers: {
      "Content-Type":
      "application/json"
    },

    body: JSON.stringify({

      reminder_time: choice

    })

  })

  .then(response => response.json())

  .then(data => {

    alert(data.message);

  });

}
function dailyReminder() {

let hour =
new Date().getHours();

if(

Notification.permission
!== "granted"

){

return;

}

let choice =

document.getElementById(
"reminderTime"
).value;

/* MORNING */

if(

choice === "morning"

&&

hour === 8

){

new Notification(

"📚 Study Planner",

{

body:
"Good Morning! Check today's study plan."

}

);

}

/* EVENING */

if(

choice === "evening"

&&

hour === 18

){

new Notification(

"📚 Study Planner",

{

body:
"Good Evening! Don't forget today's tasks."

}

);

}

}
function editSubject(index) {

  let item = subjects[index];

  document.getElementById(
    "editIndex"
  ).value = index;

  document.getElementById(
    "editSubject"
  ).value = item.subject;

  document.getElementById(
    "editDeadline"
  ).value = item.deadline;

  document.getElementById(
    "editMarks"
  ).value = item.marks;

  document.getElementById(
    "editModal"
  ).style.display = "block";
}

function closeEditModal() {

  document.getElementById(
    "editModal"
  ).style.display = "none";
}
function saveEditedSubject() {

  let index =

    document.getElementById(
      "editIndex"
    ).value;

  let oldSubject =

    subjects[index].subject;

  let newSubject =

    document.getElementById(
      "editSubject"
    ).value;

  let newDeadline =

    document.getElementById(
      "editDeadline"
    ).value;

  let newMarks =

    document.getElementById(
      "editMarks"
    ).value;

  subjects[index].subject =
    newSubject;

  subjects[index].deadline =
    newDeadline;

  subjects[index].marks =
    newMarks;

  fetch("/update_subject", {

    method: "POST",

    headers: {

      "Content-Type":
      "application/json"

    },

    body: JSON.stringify({

      old_subject: oldSubject,

      new_subject: newSubject,

      deadline: newDeadline,

      marks: newMarks

    })

  })

  .then(response => response.json())

  .then(data => {

    console.log(data);

  });

  displaySubjects();

  closeEditModal();
}
function deleteSubject() {

  let index =

    document.getElementById(
      "editIndex"
    ).value;

  let subjectName =

    subjects[index].subject;

  let confirmDelete = confirm(

    `Delete ${subjectName} permanently?`

  );

  if (!confirmDelete) {

    return;

  }

  fetch("/delete_subject", {

    method: "POST",

    headers: {

      "Content-Type":
      "application/json"

    },

    body: JSON.stringify({

      subject: subjectName

    })

  })

  .then(response => response.json())

  .then(data => {

    console.log(data.message);

    subjects.splice(index, 1);

    displaySubjects();

    closeEditModal();

    alert(
      "✅ Subject Deleted"
    );

  });

}