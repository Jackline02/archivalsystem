// Function to handle switching between dashboard sections
function showSection(sectionId) {
    // Hide all sections
    document.querySelectorAll('.dashboard-section').forEach(section => {
        section.classList.remove('active');
    });

    // Show the requested section
    const targetSection = document.getElementById(sectionId);
    if (targetSection) {
        targetSection.classList.add('active');
    }

    // Only load projects when the "View Records" section is explicitly shown
    if (sectionId === 'view-records') {
        // Load projects with the current search/sort settings.
        // Reading the values ensures we start with the selected sort order (default is 'desc').
        const searchInput = document.getElementById('searchInput');
        const query = searchInput ? searchInput.value.trim() : '';
        const sortSelect = document.getElementById('yearSortSelect');
        const sortOrder = sortSelect ? sortSelect.value : 'desc';
        
        loadProjects(query, sortOrder);
    }
}

// Function to handle form submission (add project)
document.getElementById('addProjectForm').addEventListener('submit', function(event) {
    event.preventDefault(); // Stop the form from submitting normally
    const form = event.target;
    const formData = new FormData(form);
    const jsonData = {};
    formData.forEach((value, key) => {
        jsonData[key] = value;
    });

    fetch('/add_project', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(jsonData),
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert('Project added successfully!');
            form.reset(); // Clear the form fields
            // After a successful submission, switch to and load the view records section
            showSection('view-records');
        } else {
            alert('Error adding project: ' + data.message);
        }
    })
    .catch(error => console.error('Error:', error));
});

/**
 * Function to load projects from the backend with filtering and sorting.
 * @param {string} searchQuery - The text to filter projects by.
 * @param {string} sortOrder - 'asc' for ascending year, 'desc' for descending year.
 */
function loadProjects(searchQuery = '', sortOrder = 'desc') {
    const tableBody = document.getElementById('projectsTableBody');
    if (!tableBody) return; 
    tableBody.innerHTML = ''; // Clear existing rows

    let url = '/get_projects';
    const params = new URLSearchParams();
    
    // 1. Add search query for filtering
    if (searchQuery) {
        params.append('query', searchQuery);
    }
    
    // 2. Add sorting parameter for ordering by year
    params.append('sort', sortOrder);

    // Append all parameters to the URL
    if (params.toString()) {
        url += `?${params.toString()}`;
    }

    fetch(url)
        .then(response => response.json())
        .then(projects => {
            if (projects.length > 0) {
                projects.forEach(project => {
                    const row = document.createElement('tr');
                    
                    // project.year is now sent by the backend /get_projects route
                    row.innerHTML = `
                        <td>${project.title}</td>
                        <td>${project.student_name}</td>
                        <td>${project.category}</td>
                        <td>${project.year || 'N/A'}</td> 
                        <td>
                            <button class="action-btn view-btn" onclick="viewProjectDetails(${project.id})">View</button>
                            <button class="action-btn edit-btn" onclick="editProject(${project.id})">Edit</button>
                            <button class="action-btn delete-btn" onclick="deleteProject(${project.id})">Delete</button>
                        </td>
                    `;
                    tableBody.appendChild(row);
                });
            } else {
                // Changed colspan to 5 to account for the new 'Year' column
                tableBody.innerHTML = '<tr><td colspan="5" class="no-records">No projects found.</td></tr>';
            }
        })
        .catch(error => console.error('Error fetching projects:', error));
}

// Function to handle the search and sort action
// This function combines reading the search input and the sort selection
function searchProjects() {
    const searchInput = document.getElementById('searchInput');
    const sortSelect = document.getElementById('yearSortSelect');
    
    const query = searchInput.value.trim();
    const sortOrder = sortSelect.value;
    
    loadProjects(query, sortOrder);
}

// Function to redirect to the view details page
function viewProjectDetails(projectId) {
    window.location.href = `/view_project/${projectId}`;
}

// Function to handle the edit action
function editProject(projectId) {
    window.location.href = '/edit_project/' + projectId;
}

// Function to handle the delete action
function deleteProject(projectId) {
    if (confirm('Are you sure you want to delete this project?')) {
        fetch('/delete_project/' + projectId, {
            method: 'DELETE',
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('Project deleted successfully!');
                // Reload projects after deletion, maintaining current search/sort state
                searchProjects(); 
            } else {
                alert('Error deleting project: ' + data.message);
            }
        })
        .catch(error => console.error('Error:', error));
    }
}

// Event listener that runs ONCE when the page loads
document.addEventListener('DOMContentLoaded', function() {
    // Check URL hash to load the correct section
    const section = window.location.hash.substring(1);
    if (section) {
        showSection(section);
    } else {
        // Default to 'add-project' if no hash is found
        showSection('add-project'); 
    }
});
