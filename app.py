"""
instantgram - Instagram Profile Analyzer
Author  : bio-colab
GitHub  : https://github.com/bio-colab/instantgram
License : MIT

Usage:
    python app.py --username <username>
    python app.py --username <username> --limit 20
    python app.py --username <username> --login
    python app.py --username <username> --login --session-user <ig_username>
"""

import instaloader
import os
import sys
import requests
import json
import datetime
import argparse
import getpass
from PIL import Image


# ─────────────────────────────────────────────
# CLI Arguments
# ─────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(
        prog="instantgram",
        description="Instagram profile analyzer — extract posts, stats, and media.",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--username", "-u",
        required=True,
        help="Instagram username to analyze (without @)"
    )
    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=12,
        help="Number of posts to analyze (default: 12)"
    )
    parser.add_argument(
        "--login",
        action="store_true",
        help="Login with your Instagram account (avoids rate-limiting)"
    )
    parser.add_argument(
        "--session-user",
        default=None,
        help="Your Instagram username for session (used with --login)"
    )
    parser.add_argument(
        "--output", "-o",
        default="instagram_data",
        help="Output folder name (default: instagram_data)"
    )
    parser.add_argument(
        "--no-media",
        action="store_true",
        help="Skip downloading post media (faster, data only)"
    )
    return parser.parse_args()


# ─────────────────────────────────────────────
# Session / Login
# ─────────────────────────────────────────────

def setup_loader(login: bool, session_user: str | None) -> instaloader.Instaloader:
    """Create Instaloader instance, optionally with an authenticated session."""
    L = instaloader.Instaloader(
        download_pictures=False,
        download_videos=False,
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=False,
        quiet=True,
    )

    if login:
        ig_user = session_user or input("📧 Your Instagram username: ").strip()
        session_file = f".session_{ig_user}"

        # Try loading saved session first
        if os.path.exists(session_file):
            try:
                L.load_session_from_file(ig_user, session_file)
                print(f"✅ Loaded saved session for @{ig_user}")
                return L
            except Exception:
                print("⚠️  Saved session expired — logging in again...")

        # Fresh login
        try:
            password = getpass.getpass("🔑 Password (hidden): ")
            L.login(ig_user, password)
            L.save_session_to_file(session_file)
            print(f"✅ Logged in as @{ig_user} — session saved to {session_file}")
        except instaloader.exceptions.BadCredentialsException:
            print("❌ Wrong username or password.")
            sys.exit(1)
        except instaloader.exceptions.TwoFactorAuthRequiredException:
            code = input("📱 Two-factor code: ").strip()
            L.two_factor_login(code)
            L.save_session_to_file(session_file)
            print("✅ 2FA login successful.")
        except Exception as e:
            print(f"❌ Login error: {e}")
            sys.exit(1)

    return L


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

def download_file(url: str, dest: str) -> bool:
    """Download a remote file to dest. Returns True on success."""
    try:
        r = requests.get(url, stream=True, timeout=15)
        if r.status_code == 200:
            with open(dest, "wb") as f:
                for chunk in r.iter_content(8192):
                    f.write(chunk)
            return True
    except Exception:
        pass
    return False


def make_thumbnail(src: str, dest: str, size: tuple = (400, 400)) -> None:
    """Create a resized thumbnail from an image file."""
    try:
        img = Image.open(src)
        img.thumbnail(size, Image.LANCZOS)
        img.save(dest, quality=85)
    except Exception:
        pass


def format_number(n: int) -> str:
    """Format large numbers with K/M suffix."""
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}K"
    return str(n)


# ─────────────────────────────────────────────
# Core Extraction
# ─────────────────────────────────────────────

def fetch_profile(L: instaloader.Instaloader, username: str) -> instaloader.Profile:
    print(f"\n🔍 Fetching profile: @{username}")
    try:
        profile = instaloader.Profile.from_username(L.context, username)
    except instaloader.exceptions.ProfileNotExistsException:
        print(f"❌ Profile @{username} does not exist.")
        sys.exit(1)
    except instaloader.exceptions.PrivateProfileNotFollowedException:
        print(f"❌ @{username} is private and you are not following them.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error fetching profile: {e}")
        sys.exit(1)
    return profile


def build_profile_data(profile: instaloader.Profile) -> dict:
    return {
        "username": profile.username,
        "full_name": profile.full_name,
        "biography": profile.biography,
        "external_url": profile.external_url,
        "followers": profile.followers,
        "following": profile.followees,
        "posts_count": profile.mediacount,
        "is_private": profile.is_private,
        "is_verified": profile.is_verified,
        "profile_pic_url": profile.profile_pic_url,
        "extracted_date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def extract_posts(
    profile: instaloader.Profile,
    posts_folder: str,
    limit: int,
    download_media: bool,
) -> tuple[list[dict], dict]:
    """
    Iterate over posts, collect data, optionally download media.
    Returns (all_posts, engagement_stats).
    """

    engagement_stats = {
        "total_likes": 0,
        "total_comments": 0,
        "video_posts": 0,
        "image_posts": 0,
        "hashtags_count": {},
        "best_performing": None,
        "worst_performing": None,
    }
    all_posts = []

    print(f"📦 Extracting up to {limit} posts...\n")

    for index, post in enumerate(profile.get_posts(), start=1):
        if index > limit:
            break

        post_folder = os.path.join(posts_folder, str(index))
        os.makedirs(post_folder, exist_ok=True)

        engagement_rate = (
            round((post.likes + post.comments) / profile.followers * 100, 4)
            if profile.followers > 0
            else 0
        )

        post_data: dict = {
            "id": index,
            "shortcode": post.shortcode,
            "date": post.date_utc.strftime("%Y-%m-%d %H:%M:%S"),
            "timestamp": int(post.date_utc.timestamp()),
            "likes": post.likes,
            "comments": post.comments,
            "is_video": post.is_video,
            "caption": post.caption if post.caption else "",
            "hashtags": post.caption_hashtags,
            "mentions": post.caption_mentions,
            "location": str(post.location) if post.location else "",
            "tagged_users": (
                [u.username for u in post.tagged_users]
                if post.tagged_users
                else []
            ),
            "typename": post.typename,
            "url": post.url,
            "instagram_url": f"https://www.instagram.com/p/{post.shortcode}/",
            "engagement_rate": engagement_rate,
            "media_downloaded": False,
        }

        # Video-specific fields
        if post.is_video:
            post_data["video_url"] = post.video_url
            post_data["video_views"] = post.video_view_count
            post_data["video_duration"] = post.video_duration
            engagement_stats["video_posts"] += 1
        else:
            engagement_stats["image_posts"] += 1

        # Accumulate stats
        engagement_stats["total_likes"] += post.likes
        engagement_stats["total_comments"] += post.comments

        # Best / worst post
        if (
            engagement_stats["best_performing"] is None
            or post.likes > engagement_stats["best_performing"]["likes"]
        ):
            engagement_stats["best_performing"] = post_data

        if (
            engagement_stats["worst_performing"] is None
            or post.likes < engagement_stats["worst_performing"]["likes"]
        ):
            engagement_stats["worst_performing"] = post_data

        # Hashtag frequency
        for tag in post.caption_hashtags:
            engagement_stats["hashtags_count"][tag] = (
                engagement_stats["hashtags_count"].get(tag, 0) + 1
            )

        # Download media
        if download_media:
            if post.is_video:
                media_url = post.video_url
                media_file = os.path.join(post_folder, "media.mp4")
            else:
                media_url = post.url
                media_file = os.path.join(post_folder, "media.jpg")

            success = download_file(media_url, media_file)
            post_data["media_downloaded"] = success

            if success and not post.is_video:
                thumb_file = os.path.join(post_folder, "thumbnail.jpg")
                make_thumbnail(media_file, thumb_file)

        all_posts.append(post_data)

        status = "🎬" if post.is_video else "🖼️"
        print(
            f"  {status} Post {index:>3} | "
            f"❤️ {format_number(post.likes):>6} | "
            f"💬 {format_number(post.comments):>5} | "
            f"📈 {engagement_rate:.3f}%"
        )

    return all_posts, engagement_stats


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────

def main():
    args = parse_args()

    # Setup instaloader
    L = setup_loader(args.login, args.session_user)

    # Fetch profile
    profile = fetch_profile(L, args.username)
    profile_data = build_profile_data(profile)

    print(f"\n👤 {profile_data['full_name']} (@{profile_data['username']})")
    print(f"   Followers : {format_number(profile_data['followers'])}")
    print(f"   Following : {format_number(profile_data['following'])}")
    print(f"   Posts     : {profile_data['posts_count']}")
    print(f"   Private   : {'Yes' if profile_data['is_private'] else 'No'}")
    print(f"   Verified  : {'Yes' if profile_data['is_verified'] else 'No'}")

    if profile_data["is_private"]:
        print("\n⚠️  Profile is private. Only public data will be available.")

    # Folders
    main_folder = args.output
    posts_folder = os.path.join(main_folder, "posts")
    os.makedirs(posts_folder, exist_ok=True)

    # Profile picture
    print("\n📸 Downloading profile picture...")
    pic_file = os.path.join(main_folder, "profile_pic.jpg")
    if download_file(profile_data["profile_pic_url"], pic_file):
        print("   ✅ Saved.")
    else:
        print("   ⚠️  Could not download profile picture.")

    # Extract posts
    all_posts, engagement_stats = extract_posts(
        profile=profile,
        posts_folder=posts_folder,
        limit=args.limit,
        download_media=not args.no_media,
    )

    if not all_posts:
        print("\n⚠️  No posts found or profile is private.")
        sys.exit(0)

    # Build final analysis object
    analysis_data = {
        "profile": profile_data,
        "posts": all_posts,
        "statistics": engagement_stats,
        "summary": {
            "avg_likes": round(
                engagement_stats["total_likes"] / len(all_posts), 2
            ),
            "avg_comments": round(
                engagement_stats["total_comments"] / len(all_posts), 2
            ),
            "avg_engagement_rate": round(
                sum(p["engagement_rate"] for p in all_posts) / len(all_posts), 4
            ),
            "posts_analyzed": len(all_posts),
            "hashtags_used": len(engagement_stats["hashtags_count"]),
            "top_hashtags": sorted(
                engagement_stats["hashtags_count"].items(),
                key=lambda x: x[1],
                reverse=True,
            )[:10],
            "media_downloaded": not args.no_media,
            "analysis_date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        },
    }

    # Save JSON
    json_file = os.path.join(main_folder, "data_analysis.json")
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(analysis_data, f, ensure_ascii=False, indent=2, default=str)

    # Summary
    s = analysis_data["summary"]
    print(f"\n{'─'*50}")
    print(f"✅ Done! {s['posts_analyzed']} posts analyzed.")
    print(f"   Avg Likes      : {format_number(int(s['avg_likes']))}")
    print(f"   Avg Comments   : {format_number(int(s['avg_comments']))}")
    print(f"   Avg Engagement : {s['avg_engagement_rate']:.3f}%")
    print(f"   Hashtags used  : {s['hashtags_used']}")
    print(f"\n💾 Data saved to: {json_file}")
    print(f"{'─'*50}\n")


if __name__ == "__main__":
    main()
