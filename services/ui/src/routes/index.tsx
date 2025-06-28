import { component$ } from '@builder.io/qwik';

export default component$(() => {
  return (
    <div class="min-h-screen bg-base-200 text-base-content">
      <div class="container mx-auto px-4 py-12">
        {/* Hero Section */}
        <div class="text-center mb-10">
          <h1 class="text-4xl font-bold mb-4">Find the Best Free Online Courses</h1>
          <p class="text-lg text-gray-600">
            Search across edX, MIT OCW, and more — all in one place.
          </p>
        </div>

        {/* Search Bar */}
        <div class="flex justify-center mb-8">
          <input
            type="text"
            placeholder="Search for a course..."
            class="input input-bordered w-full max-w-xl"
          />
        </div>

        {/* Placeholder for Search Results */}
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map((id) => (
            <div key={id} class="card bg-base-100 shadow-xl">
              <div class="card-body">
                <h2 class="card-title">Course Title {id}</h2>
                <p>Short description of the course goes here.</p>
                <div class="card-actions justify-end">
                  <button class="btn btn-primary btn-sm">View</button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
});
