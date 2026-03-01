import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re

def download_image(url, output_dir, file_name):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Referer': 'https://www.archdaily.com/'
    }
    try:
        response = requests.get(url, headers=headers, stream=True)
        response.raise_for_status()

        file_path = os.path.join(output_dir, file_name)
        with open(file_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        print(f"Downloaded: {file_name}")
        return file_path
    except Exception as e:
        print(f"Failed to download {url}: {e}")
        return None

def fetch_high_res_images(url, output_dir):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching the URL: {e}")
        return

    soup = BeautifulSoup(response.content, 'html.parser')

    # ArchDaily usually has links to large images ending in 'large_jpg' or inside gallery anchor tags
    # Let's check for medium_jpg and replace with large_jpg to get highest quality.

    high_res_urls = set()

    # Approach 1: Find all images with medium_jpg in their src and convert to large_jpg
    for img in soup.find_all('img'):
        src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
        if src and 'medium_jpg' in src:
            # Change medium_jpg to large_jpg for higher resolution
            high_res_url = src.replace('medium_jpg', 'large_jpg')
            # Remove query parameters if they exist for clean filename, though they might be needed for request.
            # We'll request with query params, but parse filename without them.
            high_res_urls.add(high_res_url)

    # Approach 2: Look for gallery image links directly
    for a in soup.find_all('a', class_='gallery-image'):
        href = a.get('href')
        if href and (href.endswith('.jpg') or href.endswith('.png')):
            high_res_urls.add(urljoin(url, href))

    # Look for image links in the page structure
    for link in soup.find_all('link', rel='preload'):
        href = link.get('href')
        if href and 'large_jpg' in href:
            high_res_urls.add(href)

    # Let's also check inline scripts for JSON data containing images
    for script in soup.find_all('script'):
        if script.string:
            # Find URLs ending in large_jpg or similar inside scripts
            matches = re.findall(r'https://[^"\']*?large_jpg[^"\']*', script.string)
            for match in matches:
                # remove escaping backslashes if any
                clean_url = match.replace('\\', '')
                high_res_urls.add(clean_url)

    print(f"Found {len(high_res_urls)} unique high-res image URLs to download.")

    for i, img_url in enumerate(high_res_urls):
        # Extract filename
        # e.g. https://images.adsttc.com/.../large_jpg/JO_O_VITOR_SARTURI_EST_DIO_M_RCIA_LEAL_16.jpg?1768584427
        base_name = img_url.split('/')[-1]
        file_name = base_name.split('?')[0] # remove query params for saving

        # Ensure it has a reasonable name if extraction fails
        if not file_name or len(file_name) < 4:
             file_name = f"image_{i+1:03d}.jpg"

        download_image(img_url, output_dir, file_name)

if __name__ == "__main__":
    target_url = "https://www.archdaily.com/1037904/marcia-leal-hair-studio-sarturi-gumz-arquitetos"
    output_directory = "Marcia_Leal_Hair_Studio"
    fetch_high_res_images(target_url, output_directory)
