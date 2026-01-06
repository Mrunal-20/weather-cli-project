import argparse # For parsing command-line arguments
import os
import sys # Import the 'sys' module to use sys.exit()
import json #For working with JSON data (our cache)
import time  #For checking the age of the cache

from dotenv import load_dotenv  #For loading variables from .env
import requests

# Call load_dotenv() to load environment variables from the .env file
# This should be done as early as possible in the script's execution.
load_dotenv()

# Define the core components of our API request as constants.
# Using uppercase variable names is a convention to indicate that these values
# are constants and should not be changed during the program's execution.
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"
CACHE_FILE = "cache.json" # The name of our cache file
CACHE_DURATION_SECONDS= 600   #10 minutes : 10*60 = 600 seconds

# This function encapsulates the entire logic for fetching and parsing weather data.
def get_weather_data (city, api_key, units = "metric"): #units (str): The units for the API response ('metric' or 'imperial').

 # --- NEW CACHING LOGIC ---
    # 1. Check if the cache file exists.
    if os.path.exists(CACHE_FILE):
       # Use a 'with' statement for safe file handling. 'r' is for read mode 
       with open(CACHE_FILE, 'r') as f:
            try:
               # Load the entire cache file into a Python dictionary.
               cache_data = json.load(f)

                # Now, check if the data for the requested city is in our cache.
                # We use the 'in' keyword for an efficient key existence check.
               if city.lower() in cache_data:
                    city_cache = cache_data[city.lower()]
                    cached_timestamp = city_cache.get("timestamp", 0)

                     # Get the current time as a Unix timestamp
                    current_time= time.time()

                     # Calculate the age of the cached data
                    age_seconds = current_time - cached_timestamp

                     # Check if the cache is still valid
                    if age_seconds < CACHE_DURATION_SECONDS:
                        print(f"DEBUG: Cache hit for {city}. Using cached data.")
                         # By returning here, we exit the function immediately.
                        # The code below this block will NOT be executed.
                          # Return the weather data directly from the cache
                        return city_cache["data"] 
                    else:
                        print(f"DEBUG: Cache for {city} is stale. Fetching new data.")

            except json.JSONDecodeError:
                # This error occurs if the file is empty or contains malformed JSON.
                # We can safely ignore it and proceed as if the cache is empty
                print("DEBUG: Cache file is empty or corrupted. A new file will be created.")

# If cache doesn't exist or is invalid, proceed with the API call.
    print(f"DEBUG:Making a new API call for '{city}'. ")
 
# Construct the full API request URL by combining the base URL and the parameters.
# We use an f-string for a clean and readable way to embed our variables
# directly into the string.
# The '?' character separates the base URL from the query parameters.
# The '&' character separates each key-value pair in the query parameters.
# 'q' is the parameter for the city name.
# 'appid' is the parameter for your API key, as required by the OpenWeatherMap API.
    request_url = f"{BASE_URL}?q={city}&appid={api_key}&units={units}"

# The try block lets you test a block of code for errors.
    try:

# Use the requests library to send an HTTP GET request to the constructed URL.
# The server's response is captured in a Response object, which we name 'response'.
# This object contains not just the data we asked for, but also metadata like
# the status code, headers, and more.
# This is the core action. We are calling the get() function from the requests library and passing our fully constructed request_url as the argument.
        response = requests.get(
            BASE_URL, 
            params= {
                "q": city,
                "appid":api_key,
                "units":units
            }
        )
        response.raise_for_status()   # Raise an exception for bad status codes (4xx or 5xx)

        data = response.json()
    
        weather_info = {
            "city":data['name'],
            "temperature":data['main']['temp'],
            "humidity":data['main']['humidity'],
            "description":data['weather'][0]['description'],
        }

       # 1. Read the existing cache data first.
        cache_data = {}
        if os.path.exists(CACHE_FILE):
            with open(CACHE_FILE, 'r') as f:
                try:
                    cache_data = json.load(f)
                except json.JSONDecodeError:
                    # File is corrupt or empty, start fresh
                    pass

        # 2. Update the cache with the new data and a current timestamp.
        #  The structure is {'city_name': {'data': {...}, 'timestamp': ...}}        
        cache_data[city.lower()] = {
            "data": weather_info,
            "timestamp": time.time()
        }

        # 3. Write the entire updated dictionary back to the cache file.
        #    'w' mode overwrites the file. indent=4 makes it readable.
        with open(CACHE_FILE, 'w') as f:
            json.dump(cache_data, f, indent=4)

        print(f"DEBUG: Saved new data for '{city}' to cache.")    

        return weather_info

# NEW: Add a specific 'except' block for HTTP errors.
# This block will catch exceptions raised by response.raise_for_status().
    except requests.exceptions.HTTPError as http_err:
     # Check specifically for a 401 Unauthorized error.
        if http_err.response.status_code == 401 :
            print("Error: Invalid API Key. Please check your API_KEY variable")
        elif http_err.response.status_code == 404:
            print("Error: City not found. Please check the spelling of your city name.")
        else:  
            print(f"An API Error has occurred: {http_err}")    # The error message from the library is often very informative.
        return None # Return None to indicate failure


# The except block lets you handle the error.
# We catch the base exception for the requests library.
    except requests.exceptions.RequestException as e:
 # This will catch any network-related errors (e.g., no internet, DNS failure).
        print(f"Network error: Could not connect to the weather service.")
        print(f"Details: {e}")

        return None # Return None to indicate failure


# --- NEW FUNCTION DEFINITION ---

# This function is responsible only for presenting the data to the user
def display_weather_data(data, units):
    
    #  Determine the correct temperature symbol based on the units.
    #    This is a great use for a Python ternary operator.
    unit_symbol= "°C" if units=="metric" else "°F"  

# All the presentation logic is now neatly contained in this function.
    print()
    print(f"Weather in {data['city']}")
    print("-"*20)
    print(f"Temperature: {data['temperature']}{unit_symbol}")
    print(f"Humidity: {data['humidity']}%")
    print(f"Conditions: {data['description'].capitalize()}")
    print()

# --- SCRIPT EXECUTION STARTS HERE ---

# This function orchestrates the main logic of the script.
def main():

     # Create the top-level parser object
    parser = argparse.ArgumentParser(description="Get the current weather for the specific city.")

    # NEW: Add a positional argument for the city name.
    # The name 'city' is what we'll use to access the value later.
    # Because it doesn't start with a '-' or '--', argparse treats it as positional.
    # Positional arguments are required by default.
    parser.add_argument("city", help="The name of the city to get the weather for.")

    # Add an optional argument for the units.
    # 'choices' restricts the input to the given values.
    # 'default' sets a fallback value if the argument is not provided.
    parser.add_argument(
        "--units",
        choices=['metric', 'imperial'],
        default= "metric",
        help = "The units for temperature (metric = Celsius, imperial=Fahrenheit). Default : metric"

    )
    # This line reads the command-line input and returns the parsed arguments.
    args = parser.parse_args()

    # Retrieve the API key from the environment variable.
    # os.getenv() will return the value of the key, or None if it's not found.
    api_key = os.getenv("OPENWEATHER_API_KEY")

     # Add a check to ensure the API key is available.
    # This provides a clear error to the user if the .env file is missing or misconfigured.
    if not api_key:
        print("Error: OPENWEATEHR_API_KEY not found.")
        print("Please create a new .env file and add your API key to it.")
        sys.exit(1) # An exit code of 1 (or any non-zero number) is a standard convention to signal that a program ended with an error.
        
     # For learning purposes, let's print the 'args' object to see what it contains.
    # You can remove this line after you understand its output.
    print(f"DEBUG: Parsed arguments: {args}")

# Call the function to get the weather data.
    weather_data = get_weather_data(args.city, api_key, args.units)

# --- SIMPLIFIED LOGIC ---
# Check if the function returned valid data, and if so, pass it to the display function.
    if weather_data:
    # The main block is now just a single, descriptive function call.
        display_weather_data(weather_data, args.units)

    # This is the standard entry point for a Python script.
# The condition checks if the script is being executed directly.
if __name__ == "_main_" :
    # If it is, we call our main function to start the program.
    main()
